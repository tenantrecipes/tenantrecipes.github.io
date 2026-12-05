#!/usr/bin/env python3
"""Build a compact retrieval index for the site chat from the BUILT site (dist/).

Usage: python3 build_index.py --dist <path to built site dist/> [--out worker/src/index.json]
Index v2 (smarter chat). Only content inside <main> is indexed (no nav/footer/scripts).
Pages are split on heading boundaries into ~900-char chunks. Every chunk keeps its page
(doc table: title, path, kind) and the section heading it sits under, so the Worker can
show "Title > Section" and a URL in the model context. A summary chunk (title + meta
description) is added per page. Terms are stemmed with the SAME rules as worker/src/text.js
(tests/index-parity.mjs checks that). Heading tokens count x2; title tokens x3 in the Summary chunk only (BM25F-style tf).
"""
import argparse, html, json, math, os, re, sys
from html.parser import HTMLParser

SECTIONS = ("recipes", "guides", "news", "security", "tools", "policies", "code", "ai", "ignite", "links")
TOP_PAGES = ("about.html", "methodology.html", "privacy.html", "newsletter.html")
SKIP_CLASS = ("shr", "news", "ps-", "tgs", "sf-", "sponsor", "nx", "vs", "vh", "vc", "ph-chips", "btt", "sx-")
SKIP_TAGS = {"script", "style", "nav", "footer", "header", "svg", "noscript", "form", "button", "aside"}
BLOCK = {"p", "li", "h1", "h2", "h3", "h4", "pre", "tr", "dd", "dt", "blockquote", "td", "th", "div", "section"}
STOP = set("a an and are as at be by for from has have how i in is it its of on or that the this to was what when where which who why will with you your can do does not no yes if then than into about use using should would could may might also".split())
CHUNK = 900
MAXP = 1400
SITE = "https://tenantrecipes.com/"

class Extract(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_main = 0; self.skip = 0; self.stack = []; self.parts = []; self.title = ""; self._t = False; self.desc = ""
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title": self._t = True
        if tag == "meta" and a.get("name") == "description": self.desc = a.get("content", "")
        if tag == "main": self.in_main += 1
        if self.stack and tag == self.stack[-1][0]: self.stack[-1][1] += 1
        cls = (a.get("class") or "").split()
        if self.in_main and not self.stack and any(c.startswith(SKIP_CLASS) for c in cls):
            self.stack.append([tag, 1]); self.skip += 1
        if self.in_main and tag in SKIP_TAGS: self.skip += 1
        if self.in_main and not self.skip and tag in BLOCK: self.parts.append("\n")
        if self.in_main and not self.skip and tag in ("h1", "h2", "h3"): self.parts.append("## ")
    def handle_endtag(self, tag):
        if tag == "title": self._t = False
        if self.in_main and tag in SKIP_TAGS and self.skip: self.skip -= 1
        if self.stack and tag == self.stack[-1][0]:
            self.stack[-1][1] -= 1
            if self.stack[-1][1] == 0: self.stack.pop(); self.skip -= 1
        if tag == "main" and self.in_main: self.in_main -= 1
        if self.in_main and tag in BLOCK: self.parts.append("\n")
    def handle_data(self, d):
        if self._t: self.title += d
        elif self.in_main and not self.skip: self.parts.append(d)

def norm(s):
    s = s.lower()
    for a, b in (("å", "a"), ("ä", "a"), ("ö", "o"), ("é", "e"), ("’", "'")):
        s = s.replace(a, b)
    return s

def stem(t):  # keep identical to worker/src/text.js
    if re.search(r"\d", t): return t
    if len(t) > 4 and t.endswith("ies"): t = t[:-3] + "y"
    elif len(t) > 4 and t.endswith("sses"): t = t[:-2]
    elif len(t) > 3 and t.endswith("s") and not t.endswith(("ss", "us", "is")): t = t[:-1]
    if len(t) > 6 and t.endswith("ing"): t = t[:-3]
    elif len(t) > 5 and t.endswith("ed"): t = t[:-2]
    if len(t) > 4 and t.endswith("e"): t = t[:-1]
    return t

def tokens(s):  # keep identical to worker/src/text.js
    out = []
    for raw in re.findall(r"[a-z0-9][a-z0-9.\-]{0,38}", norm(s)):
        t = raw.rstrip(".-")
        if len(t) < 2: continue
        parts = [t]
        if "-" in t:
            parts += [p for p in t.split("-") if len(p) >= 3]
        for p in parts:
            if p in STOP: continue
            out.append(stem(p))
    return out

KINDS = {"recipes": "Recipe", "guides": "Guide", "news": "News", "security": "Security entry", "tools": "Tool", "policies": "Policy template", "code": "Code snippet", "ai": "AI page", "ignite": "Ignite", "links": "Links"}

def split_long(p):
    if len(p) <= MAXP: return [p]
    out, cur = [], ""
    for s in re.split(r"(?<=[.!?])\s+", p):
        if cur and len(cur) + len(s) > CHUNK: out.append(cur); cur = ""
        cur = (cur + " " + s).strip()
    if cur: out.append(cur)
    return [x[:MAXP] for x in out]

def chunk_text(text):
    """-> [(heading, text)]. A new heading starts a new chunk unless the open one is tiny."""
    out, cur, head, cur_head = [], "", "", ""
    def flush():
        nonlocal cur, cur_head
        if cur.strip(): out.append((cur_head, cur.strip()))
        cur = ""
    for line in text.split("\n"):
        p = re.sub(r"[ \t\r\f\v]+", " ", line).strip()
        if len(p) <= 2: continue
        if p.startswith("## "):
            head = p[3:].strip()
            if re.match(r"(?i)^(sources?|official references?|references?)$", head): head = ""   # link lists: the text after them belongs to the previous topic
            if len(cur) >= 250: flush()
            continue
        for q in split_long(p):
            if cur and len(cur) + len(q) > CHUNK: flush()
            if not cur: cur_head = head
            cur = (cur + "\n" + q) if cur else q
    flush()
    return out

def main():
    ap = argparse.ArgumentParser()
    here = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument("--dist", required=True)
    ap.add_argument("--out", default=os.path.join(here, "worker", "src", "index.json"))
    a = ap.parse_args()
    files = []
    for root, _, fs in os.walk(a.dist):
        rel = os.path.relpath(root, a.dist)
        top = rel.split(os.sep)[0]
        for f in fs:
            if not f.endswith(".html"): continue
            if (rel == "." and f in TOP_PAGES) or top in SECTIONS:
                files.append(os.path.join(root, f))
    docs, chunks, tfs, dls = [], [], [], []
    for path in sorted(files):
        raw = open(path, encoding="utf-8", errors="ignore").read()
        if 'name="robots" content="noindex' in raw: continue
        ex = Extract(); ex.feed(raw)
        title = html.unescape(ex.title).split(" | ")[0].split(" — ")[0].strip()
        rel = os.path.relpath(path, a.dist).replace(os.sep, "/")
        url = rel[:-10] if rel.endswith("index.html") else rel
        top = rel.split("/")[0]
        body = re.sub(r"(?<=\d{4})(?=Last verified|Source on this site|Sources)", " ", "".join(ex.parts))
        mv = re.search(r"Last verified (\d{1,2} [A-Z][a-z]{2} \d{4})", body)
        # page boilerplate that only adds noise to ranking and to the model context
        body = re.sub(r"Published \d{1,2} [A-Z][a-z]{2} \d{4}.{0,80}?Version history\s*Sources", "", body)
        body = re.sub(r"Every step was compared with these sources\. Full verification details are at the end of the page\.", "", body)
        body = "\n".join(l for l in body.split("\n") if not re.match(r"\s*(Related\b|More KQL snippets|← Back|Download checklist)", l) and not re.search(r"learn\.microsoft\.com\s*·\s*checked|^\s*Plan a Microsoft", l))
        parts = []
        desc = html.unescape(ex.desc).strip()
        if desc: parts.append(("Summary", desc))
        parts += chunk_text(body)
        if not parts: continue
        di = len(docs)
        hub = url.endswith("/") or re.match(r"^[a-z]+/[a-z]+\.html$", url) is not None   # section hubs / listing pages: ranked a bit lower than the page they list
        docs.append({"u": url, "t": title, "k": KINDS.get(top, "Page"), **({"v": mv.group(1)} if mv else {}), **({"hub": 1} if hub else {})})
        ttoks = tokens(title)
        for h, c in parts:
            cid = len(chunks)
            chunks.append({"d": di, "h": h, "x": c})
            ctoks = tokens(c)
            tf = {}
            # title tokens count x3 only in the page's Summary chunk (an anchor for title matches);
            # other chunks rank on their own text + heading so that body chunks beat link lists.
            for t in (ttoks * 3 if h == "Summary" else []) + tokens(h) * 2 + ctoks:
                tf[t] = tf.get(t, 0) + 1
            tfs.append(tf)
            dls.append(len(ctoks) + (len(ttoks) * 3 if h == "Summary" else 0) + len(tokens(h)) * 2)
    N = len(chunks)
    df = {}
    for tf in tfs:
        for t in tf: df[t] = df.get(t, 0) + 1
    common = sorted(t for t, n in df.items() if n >= N * 0.35)   # no ranking value; the Worker ignores them in coverage checks
    cs = set(common)
    postings = {}
    for cid, tf in enumerate(tfs):
        for t, n in tf.items():
            if t not in cs: postings.setdefault(t, []).append([cid, n])
    out = {"v": 2, "n": N, "avgdl": round(sum(dls) / max(N, 1), 2), "dl": dls, "docs": docs, "chunks": chunks, "common": common, "post": postings}
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(out, open(a.out, "w"), separators=(",", ":"), ensure_ascii=False)
    print(f"pages={len(docs)} chunks={N} terms={len(postings)} common={len(common)} bytes={os.path.getsize(a.out)}")

if __name__ == "__main__":
    main()
