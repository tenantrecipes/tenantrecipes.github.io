#!/usr/bin/env python3
"""Pre-build validation for news and cyber items.

Checks required fields, dates, unique ids and links so a bad item never
reaches the evening publish or a deploy. Hard errors fail the process
(exit 1). Flaky link checks — timeouts, 403s, and other transient
HTTP or network failures — are warnings, so CI does not break on sites
that are briefly unreachable or that block automated requests.

Usage:
  python3 tools/check_news.py                 # all items in data/news and data/cyber
  python3 tools/check_news.py --no-links      # schema, dates and ids only
  python3 tools/check_news.py --root DIR      # use another tree (tests)
  python3 tools/check_news.py --item FILE...  # specific JSON files (evening path)

Exit 0 if there are no hard errors (warnings are allowed).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import ssl
import sys
import pathlib
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, unquote
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

ROOT_DEFAULT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DEFAULT))
import build_news as NW  # noqa: E402
import build_cyber as CY  # noqa: E402

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SLUG_RE = re.compile(r'^SLUG\s*=\s*["\']([a-z0-9-]+)["\']', re.M)
STOCKHOLM = ZoneInfo("Europe/Stockholm")

# Date fields that may legally sit in the future (a rollout date, for example).
FUTURE_OK = {"effective"}

NEWS_STATUSES = {"published", "draft"}
NEWS_DATE_FIELDS = ("date", "last_verified", "effective")
CYBER_DATE_FIELDS = ("last_verified", "advisory_date", "kev_added", "created", "updated")

# Site pages that are built from code, not from a matching data/<id>.json file.
STATIC_PAGES = {
    "index.html",
    "ignite/index.html",
    "status/index.html",
    "changelog/index.html",
    "news/index.html",
    "security/index.html",
    "contact/index.html",
    "guides/index.html",
    "tools/index.html",
    "policies/index.html",
}

# Relative related-link prefix -> (data directory, suffix of the source file).
DATA_PAGES = {
    "recipes": ("data/recipes", ".json"),
    "news": ("data/news", ".json"),
    "security": ("data/cyber", ".json"),
    "tools": ("data/tools", ".json"),
    "policies": ("data/policies", ".json"),
}

# HTTP statuses that often appear on HEAD for otherwise-fine pages; retry with GET.
RETRY_GET = {400, 401, 403, 405, 406, 501}

# Hard-fail link statuses (the rest of the 4xx/5xx and transport errors are warnings).
LINK_FAIL = {404, 410}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; TenantRecipesLinkCheck/1.0; +https://tenantrecipes.com/)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en",
}

SSL_CTX = ssl.create_default_context()


@dataclass
class Issue:
    level: str  # "error" or "warning"
    path: str
    message: str

    def __str__(self):
        return f"{self.level.upper():7} {self.path}: {self.message}"


@dataclass
class Report:
    issues: list[Issue] = field(default_factory=list)
    items: int = 0
    urls_checked: int = 0

    def error(self, path, message):
        self.issues.append(Issue("error", path, message))

    def warn(self, path, message):
        self.issues.append(Issue("warning", path, message))

    @property
    def errors(self):
        return [i for i in self.issues if i.level == "error"]

    @property
    def warnings(self):
        return [i for i in self.issues if i.level == "warning"]

    @property
    def ok(self):
        return not self.errors


def today_stockholm():
    return dt.datetime.now(STOCKHOLM).date()


def parse_date(value):
    """Return a date, or a short error string if the value is not a real YYYY-MM-DD."""
    if not isinstance(value, str) or not DATE_RE.match(value):
        return None, "must be YYYY-MM-DD"
    try:
        return dt.date.fromisoformat(value), None
    except ValueError:
        return None, f"is not a real calendar date ({value})"


def check_date_fields(obj, fields, today, path, report: Report):
    for key in fields:
        if key not in obj or obj[key] in (None, ""):
            continue
        d, err = parse_date(obj[key])
        if err:
            report.error(path, f"'{key}' {err}")
        elif d > today and key not in FUTURE_OK:
            report.error(path, f"'{key}' is in the future ({obj[key]})")


def check_sources(sources, today, path, report: Report, required=True):
    if not isinstance(sources, list) or (required and not sources):
        if required:
            report.error(path, "sources must be a non-empty list")
        return
    for i, s in enumerate(sources):
        loc = f"{path} sources[{i}]"
        if not isinstance(s, dict):
            report.error(loc, "must be an object with title and url")
            continue
        if not str(s.get("title") or "").strip():
            report.error(loc, "needs a title")
        url = str(s.get("url") or "")
        if not url.startswith("https://"):
            report.error(loc, "url must be https")
        if "checked" in s and s["checked"] is not None:
            d, err = parse_date(s["checked"])
            if err:
                report.error(loc, f"'checked' {err}")
            elif d > today:
                report.error(loc, f"'checked' is in the future ({s['checked']})")


def extra_news_checks(e, fname, today, path, report: Report):
    """Checks on top of build_news._validate: status, id shape, types, calendar dates."""
    if e.get("status") and e["status"] not in NEWS_STATUSES:
        report.error(path, f"status must be one of {sorted(NEWS_STATUSES)}")
    if e.get("id") and not ID_RE.fullmatch(e["id"]):
        report.error(path, "id must be lowercase-kebab-case")
    if e.get("why") is not None and not (isinstance(e["why"], str) and e["why"].strip()):
        report.error(path, "'why' must be a non-empty string")
    if e.get("todo") is not None:
        if not (isinstance(e["todo"], list) and e["todo"] and all(isinstance(x, str) and x.strip() for x in e["todo"])):
            report.error(path, "'todo' must be a non-empty list of strings")
    if e.get("primary") is not None:
        p = e["primary"]
        if not isinstance(p, dict) or not str(p.get("title") or "").strip():
            report.error(path, "primary needs a title and https url")
    check_date_fields(e, NEWS_DATE_FIELDS, today, path, report)
    check_sources(e.get("sources"), today, path, report, required=True)
    for i, r in enumerate(e.get("related") or []):
        loc = f"{path} related[{i}]"
        if not isinstance(r, dict) or not str(r.get("title") or "").strip() or not str(r.get("url") or "").strip():
            report.error(loc, "needs title and url")
    if e.get("recipe"):
        # Existence of the recipe file is checked with the other internal links.
        if not isinstance(e["recipe"], str) or not e["recipe"].strip():
            report.error(path, "'recipe' must be a recipe id")


def extra_cyber_checks(e, today, path, report: Report):
    check_date_fields(e, CYBER_DATE_FIELDS, today, path, report)
    check_sources(e.get("sources"), today, path, report, required=bool(e.get("sources") is not None or "sources" in e))


def kind_from_obj(obj, hint=None):
    if hint in ("news", "cyber"):
        return hint
    if obj.get("type") in ("vulnerability", "hardening") or "area" in obj or "cves" in obj:
        return "cyber"
    return "news"


def rel_path(kind, obj_id):
    folder = "news" if kind == "news" else "cyber"
    return f"data/{folder}/{obj_id}.json"


def validate_one(kind, obj, fname, today, report: Report):
    path = fname or rel_path(kind, obj.get("id") or "unknown")
    validator = NW._validate if kind == "news" else CY._validate
    for msg in validator(obj, fname or (obj.get("id", "unknown") + ".json")):
        report.error(path, msg)
    if kind == "news":
        extra_news_checks(obj, fname, today, path, report)
    else:
        extra_cyber_checks(obj, today, path, report)
    return path


def load_json_file(path: pathlib.Path, report: Report):
    try:
        return json.loads(path.read_text()), None
    except json.JSONDecodeError as ex:
        report.error(str(_display(path)), f"invalid JSON ({ex})")
        return None, ex


def _display(path: pathlib.Path, root: pathlib.Path | None = None):
    try:
        return path.resolve().relative_to((root or ROOT_DEFAULT).resolve())
    except ValueError:
        return path


def load_corpus(root: pathlib.Path, report: Report):
    """Load every news and cyber file under root. Invalid JSON is recorded and skipped."""
    items = []  # (kind, obj, path_str, file_path)
    for kind, folder in (("news", "news"), ("cyber", "cyber")):
        src = root / "data" / folder
        if not src.is_dir():
            continue
        for f in sorted(src.glob("*.json")):
            obj, err = load_json_file(f, report)
            if err:
                continue
            path = str(_display(f, root))
            items.append((kind, obj, path, f))
    return items


def check_unique_ids(entries, report: Report):
    """entries: iterable of (kind, obj, path). Same id may update the same collection; it may not clash."""
    by_id = defaultdict(list)
    for kind, obj, path in entries:
        oid = obj.get("id")
        if not oid:
            continue
        by_id[oid].append((kind, path))
    for oid, found in sorted(by_id.items()):
        paths = {p for _, p in found}
        kinds = {k for k, _ in found}
        if len(kinds) > 1:
            loc = ", ".join(sorted(paths))
            report.error(loc, f"id '{oid}' is used in both news and cyber")
        elif len(paths) > 1:
            loc = ", ".join(sorted(paths))
            report.error(loc, f"duplicate id '{oid}'")


def guide_slugs(root: pathlib.Path):
    slugs = set()
    gdir = root / "data" / "guides"
    if not gdir.is_dir():
        return slugs
    for f in gdir.glob("*.py"):
        m = SLUG_RE.search(f.read_text())
        if m:
            slugs.add(m.group(1))
    return slugs


def resolve_internal(url: str, root: pathlib.Path, slugs: set[str]):
    """Return None if the relative site link exists, else a short error."""
    u = urlsplit(url)
    path = unquote(u.path).lstrip("/")
    if not path:
        return "related url is empty"
    if path in STATIC_PAGES:
        return None
    if path.startswith("guides/"):
        name = path[len("guides/"):]
        if name == "index.html":
            return None
        if name.startswith("checklists/"):
            return None  # generated at build time from the matching guide
        slug = name[:-5] if name.endswith(".html") else name
        if slug in slugs:
            return None
        return f"no guide with slug '{slug}'"
    prefix, _, rest = path.partition("/")
    if prefix in DATA_PAGES:
        folder, suffix = DATA_PAGES[prefix]
        name = rest[:-5] if rest.endswith(".html") else rest
        target = root / folder / f"{name}{suffix}"
        if target.is_file():
            return None
        return f"missing {folder}/{name}{suffix}"
    return f"cannot resolve internal link '{url}'"


def collect_https(obj):
    found = []

    def walk(o):
        if isinstance(o, dict):
            u = o.get("url")
            if isinstance(u, str) and u.startswith("https://"):
                found.append(u)
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for x in o:
                walk(x)

    walk(obj)
    return found


def collect_internal(obj):
    urls = []
    for r in obj.get("related") or []:
        if isinstance(r, dict):
            u = str(r.get("url") or "")
            if u and not re.match(r"^(https?:|mailto:|#)", u):
                urls.append(u)
    recipe = obj.get("recipe")
    if isinstance(recipe, str) and recipe.strip():
        urls.append(f"recipes/{recipe}.html")
    return urls


def check_internal_links(kind, obj, path, root, slugs, report: Report):
    for url in collect_internal(obj):
        err = resolve_internal(url, root, slugs)
        if err:
            report.error(path, f"{err} (related {url})")


def _open(url, method, timeout):
    req = Request(url, method=method, headers=HEADERS)
    with urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
        return resp.getcode()


def classify_status(code):
    if isinstance(code, int) and 200 <= code < 400:
        return "ok", f"HTTP {code}"
    if code in LINK_FAIL:
        return "error", f"HTTP {code}"
    if isinstance(code, int):
        return "warning", f"HTTP {code}"
    return "warning", str(code)


def check_one_url(url, timeout):
    """Return (level, detail). level is ok, warning or error."""
    def attempt(method):
        try:
            return _open(url, method, timeout)
        except HTTPError as e:
            return e.code
        except TimeoutError:
            return "timeout"
        except URLError as e:
            reason = e.reason
            if isinstance(reason, TimeoutError) or "timed out" in str(reason).lower():
                return "timeout"
            return f"network: {reason}"
        except Exception as e:
            name = type(e).__name__
            if "time" in name.lower() or "timed out" in str(e).lower():
                return "timeout"
            return f"{name}: {e}"[:160]

    code = attempt("HEAD")
    if code in RETRY_GET or (not isinstance(code, int)):
        # Retry GET unless HEAD already proved the page is gone.
        if code not in LINK_FAIL:
            code2 = attempt("GET")
            if isinstance(code2, int) or not isinstance(code, int):
                code = code2
    level, detail = classify_status(code)
    if detail == "timeout":
        detail = "timeout"
    elif detail == "HTTP 403":
        detail = "HTTP 403 (often a bot check; treated as a warning)"
    return level, f"{url} -> {detail}"


def check_external_urls(url_owners, report: Report, timeout=8, jobs=16, opener=None):
    """url_owners: dict url -> list of item paths. opener(url)->(level, detail) is for tests."""
    if not url_owners:
        return
    report.urls_checked = len(url_owners)
    check = opener or (lambda u: check_one_url(u, timeout))
    results = {}
    if jobs <= 1 or opener:
        for url in url_owners:
            results[url] = check(url)
    else:
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            futs = {pool.submit(check, url): url for url in url_owners}
            for fut in as_completed(futs):
                url = futs[fut]
                try:
                    results[url] = fut.result()
                except Exception as e:
                    results[url] = ("warning", f"{url} -> unexpected error: {e}")
    for url, (level, detail) in sorted(results.items()):
        if level == "ok":
            continue
        # Attribute the issue to every item that cited the URL, but de-dupe the message.
        owners = url_owners[url]
        target = owners[0] if len(owners) == 1 else (owners[0] + f" (+{len(owners) - 1} more)")
        if level == "error":
            report.error(target, detail)
        else:
            report.warn(target, detail)


def validate_items(items, root, report: Report, today=None, check_links=True,
                   timeout=8, jobs=16, opener=None):
    """Validate a list of (kind, obj, path) and optionally their links against root."""
    today = today or today_stockholm()
    report.items += len(items)
    slugs = guide_slugs(root)
    for kind, obj, path in items:
        fname = pathlib.Path(path).name
        validate_one(kind, obj, fname, today, report)
        if check_links:
            check_internal_links(kind, obj, path, root, slugs, report)
    check_unique_ids(items, report)
    if check_links:
        owners = defaultdict(list)
        for kind, obj, path in items:
            for url in collect_https(obj):
                if path not in owners[url]:
                    owners[url].append(path)
        check_external_urls(owners, report, timeout=timeout, jobs=jobs, opener=opener)
    return report


def validate_tree(root, today=None, check_links=True, timeout=8, jobs=16, opener=None):
    report = Report()
    corpus = load_corpus(root, report)
    items = [(kind, obj, path) for kind, obj, path, _ in corpus]
    return validate_items(items, root, report, today=today, check_links=check_links,
                          timeout=timeout, jobs=jobs, opener=opener)


def validate_new(kind_objs, root, today=None, check_links=True, timeout=8, jobs=16, opener=None):
    """Validate new or updated items together with the existing corpus.

    kind_objs: list of (kind, obj). An incoming id may overwrite the same
    collection (an update) but must not collide with the other collection
    or with a second incoming item.
    """
    report = Report()
    today = today or today_stockholm()
    corpus = load_corpus(root, report)
    incoming_keys = {(kind, obj.get("id")) for kind, obj in kind_objs}
    items = []
    for kind, obj, path, _f in corpus:
        if (kind, obj.get("id")) in incoming_keys:
            continue  # replaced by the incoming version
        items.append((kind, obj, path))
    for kind, obj in kind_objs:
        oid = obj.get("id") or "unknown"
        items.append((kind, obj, rel_path(kind, oid)))
    # Count only the incoming items as "checked this run" in the summary? No: unique
    # id checks need the corpus, and we validate the incoming ones plus uniqueness.
    # Re-run validation only on incoming for field checks, but uniqueness on all.
    incoming_items = [(k, o, rel_path(k, o.get("id") or "unknown")) for k, o in kind_objs]
    field_report = Report()
    validate_items(incoming_items, root, field_report, today=today, check_links=check_links,
                   timeout=timeout, jobs=jobs, opener=opener)
    # Unique ids across corpus + incoming (incoming already checked against itself).
    uniq = Report()
    check_unique_ids(items, uniq)
    report.issues.extend(field_report.issues)
    report.issues.extend(uniq.issues)
    report.items = field_report.items
    report.urls_checked = field_report.urls_checked
    return report


def print_report(report: Report, stream=None):
    stream = stream or sys.stderr
    for issue in report.issues:
        print(issue, file=stream)
    print(
        f"Checked {report.items} item(s), {report.urls_checked} external URL(s): "
        f"{len(report.errors)} error(s), {len(report.warnings)} warning(s)",
        file=stream,
    )
    if report.ok:
        print("OK: news/cyber pre-build check passed", file=stream)
    else:
        print("FAILED: news/cyber pre-build check", file=stream)
    return 0 if report.ok else 1


def main(argv=None, opener=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--root", default=str(ROOT_DEFAULT), help="site repo root")
    p.add_argument("--no-links", action="store_true", help="skip internal and external link checks")
    p.add_argument("--item", nargs="+", default=[], help="specific JSON files to check as new/updated items")
    p.add_argument("--timeout", type=int, default=8, help="per-URL timeout in seconds")
    p.add_argument("--jobs", type=int, default=16, help="parallel URL checks")
    args = p.parse_args(argv)
    root = pathlib.Path(args.root).resolve()
    check_links = not args.no_links
    if args.item:
        kind_objs = []
        report = Report()
        for raw in args.item:
            f = pathlib.Path(raw)
            obj, err = load_json_file(f, report)
            if err:
                continue
            hint = "news" if "news" in f.parts else ("cyber" if "cyber" in f.parts else None)
            kind_objs.append((kind_from_obj(obj, hint), obj))
        if kind_objs:
            r = validate_new(kind_objs, root, check_links=check_links,
                             timeout=args.timeout, jobs=args.jobs, opener=opener)
            report.issues.extend(r.issues)
            report.items = r.items
            report.urls_checked = r.urls_checked
    else:
        report = validate_tree(root, check_links=check_links, timeout=args.timeout,
                               jobs=args.jobs, opener=opener)
    return print_report(report)


if __name__ == "__main__":
    sys.exit(main())
