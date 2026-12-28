#!/usr/bin/env python3
"""Post-deploy live check for https://tenantrecipes.com (draft, 28 December 2026).

Fetches the live homepage, one fresh news article (the newest news link on the homepage),
the Conditional Access check, the newsletter page and What's new, and checks for each page:
  - HTTP 200 (after redirects)
  - no double-escaped entities such as &amp;amp; in the visible HTML
    (script, style, code, pre and comments are skipped, same rule as tools/check_meta.py)
  - a non-empty <title>
  - og:title, og:description and og:image meta tags
Prints one line per page and exits 1 if any check fails, so GitHub Actions marks the run as failed.

Usage: python3 tools/check_live.py [--base https://tenantrecipes.com] [--attempts 6] [--delay 20]
Only the Python standard library is used (Python 3.11).
"""
import argparse
import re
import sys
import time
import urllib.error
import urllib.request
from html.parser import HTMLParser

DEFAULT_BASE = "https://tenantrecipes.com"
FIXED_PATHS = ["/tools/conditional-access-check/", "/newsletter.html", "/changelog/"]
UA = "TenantRecipes-live-check/1.0 (+https://tenantrecipes.com)"

DOUBLE_ESC = re.compile(r"&amp;(?:amp|lt|gt|quot|apos|nbsp|#\d+|#x[0-9a-fA-F]+);", re.I)
SKIP_BLOCKS = re.compile(r"<(script|style|code|pre)\b[^>]*>.*?</\1\s*>|<!--.*?-->", re.I | re.S)
NEWS_LINK = re.compile(r'href="(?:https://tenantrecipes\.com)?/?(news/[a-z0-9][a-z0-9-]*\.html)"', re.I)
OG_TAGS = ("og:title", "og:description", "og:image")


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self._in_title = False
        self.meta = {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self._in_title = True
        elif tag == "meta":
            key = a.get("property") or a.get("name")
            if key and key not in self.meta:
                self.meta[key] = (a.get("content") or "").strip()

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data


def fetch(url, timeout=20):
    """Return (status, final_url, text). Network errors give status 0."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            charset = r.headers.get_content_charset() or "utf-8"
            return r.status, r.geturl(), raw.decode(charset, errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, url, ""
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return 0, url, "network error: %s" % e


def check_page(label, url):
    """Return a list of problems for one page (empty list = OK)."""
    status, final, body = fetch(url)
    if status != 200:
        detail = (" (%s)" % body) if status == 0 else ""
        return ["%s: HTTP %s%s" % (label, status or "no response", detail)]
    problems = []
    visible = SKIP_BLOCKS.sub(" ", body)
    hits = DOUBLE_ESC.findall(visible)
    if hits:
        problems.append("%s: %d double-escaped entit%s in visible HTML (e.g. %s)"
                        % (label, len(hits), "y" if len(hits) == 1 else "ies", hits[0]))
    p = PageParser()
    p.feed(body)
    if not p.title.strip():
        problems.append("%s: missing or empty <title>" % label)
    for tag in OG_TAGS:
        if not p.meta.get(tag):
            problems.append("%s: missing %s" % (label, tag))
    return problems


def find_fresh_news(home_html):
    for m in NEWS_LINK.finditer(home_html):
        if m.group(1) != "news/index.html":
            return "/" + m.group(1)
    return None


def run_once(base):
    problems = []
    status, _, home = fetch(base + "/")
    home_problems = check_page("/", base + "/")
    problems += home_problems
    paths = []
    if status == 200:
        news = find_fresh_news(home)
        if news:
            paths.append(news)
        else:
            problems.append("/: no news article link found on the homepage")
    paths += FIXED_PATHS
    results = [("/", home_problems)]
    for path in paths:
        pr = check_page(path, base + path)
        results.append((path, pr))
        problems += pr
    return results, problems


def main():
    ap = argparse.ArgumentParser(description="Check the live Tenant Recipes site after a deploy.")
    ap.add_argument("--base", default=DEFAULT_BASE)
    ap.add_argument("--attempts", type=int, default=1, help="retry the whole check if it fails (deploy propagation)")
    ap.add_argument("--delay", type=int, default=20, help="seconds between attempts")
    args = ap.parse_args()
    base = args.base.rstrip("/")
    attempts = max(1, args.attempts)
    for attempt in range(1, attempts + 1):
        results, problems = run_once(base)
        print("Live check of %s (attempt %d/%d)" % (base, attempt, attempts))
        for path, pr in results:
            print("  %-45s %s" % (path, "OK" if not pr else "FAIL"))
        for pr in problems:
            print("  PROBLEM " + pr)
        if not problems:
            print("OK: %d live pages passed (HTTP 200, no &amp;amp;, title and OG tags present)" % len(results))
            return 0
        if attempt < attempts:
            time.sleep(args.delay)
    print("FAILED: %d problem(s) on the live site" % len(problems))
    return 1


if __name__ == "__main__":
    sys.exit(main())
