#!/usr/bin/env python3
"""Build a compact retrieval index for the site chat from the BUILT site (dist/).

Usage: python3 build_index.py [--dist ../m365ai/dist] [--out worker/src/index.json]
Only content inside <main> is indexed (no nav/footer/scripts). Pages are split into
~700-char chunks on paragraph/heading boundaries. The output holds chunk text plus a
small inverted index (term -> [[chunk, tf], ...]) so the Worker can rank with BM25
without scanning every chunk (keeps CPU per request low on the Workers Free plan).
For semantic search, the same chunks can be embedded into Vectorize instead.
"""
import argparse, html, json, math, os, re, sys
from html.parser import HTMLParser

SECTIONS = ("recipes", "guides", "news", "security", "tools", "policies", "code", "ai", "ignite", "links")
TOP_PAGES = ("about.html", "methodology.html", "privacy.html", "newsletter.html")
SKIP_CLASS = ("shr", "news", "ps-", "tgs", "sf-", "sponsor", "nx", "vs", "vh", "vc", "ph-chips", "btt", "sx-")
SKIP_TAGS = {"script", "style", "nav", "footer", "header", "svg", "noscript", "form", "button", "aside"}
BLOCK = {"p", "li", "h1", "h2", "h3", "h4", "pre", "tr", "dd", "dt", "blockquote", "td", "th", "div", "section"}
STOP = set("a an and are as at be by for from has have how i in is it its of on or that the this to was what when where which who why will with you your can do does not no yes if then than into about use using".split())
CHUNK = 700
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

def tokens(s):
    return [t for t in re.findall(r"[a-z0-9][a-z0-9.\-]{1,30}", s.lower()) if t not in STOP and not t.endswith(".")]

def chunk_text(text):
    paras = [re.sub(r"[ \t\r\f\v]+", " ", p).strip() for p in text.split("\n")]
    paras = [p for p in paras if len(p) > 2]
    out, cur = [], ""
    for p in paras:
        if cur and len(cur) + len(p) > CHUNK:
            out.append(cur); cur = ""
        cur = (cur + "\n" + p).strip() if cur else p[:CHUNK * 2]
    if cur: out.append(cur)
    return out

def main():
    ap = argparse.ArgumentParser()
    here = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument("--dist", default=os.path.join(here, "..", "m365ai", "dist"))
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
    chunks, postings = [], {}
    for path in sorted(files):
        raw = open(path, encoding="utf-8", errors="ignore").read()
        if 'name="robots" content="noindex' in raw: continue
        ex = Extract(); ex.feed(raw)
        title = html.unescape(ex.title).split(" | ")[0].split(" — ")[0].strip()
        rel = os.path.relpath(path, a.dist).replace(os.sep, "/")
        url = SITE + (rel[:-10] if rel.endswith("index.html") else rel)
        body = "".join(ex.parts)
        for i, c in enumerate(chunk_text(body)):
            cid = len(chunks)
            chunks.append({"u": url, "t": title, "x": c})
            tf = {}
            for t in tokens(title) * 2 + tokens(c):
                tf[t] = tf.get(t, 0) + 1
            for t, n in tf.items():
                postings.setdefault(t, []).append([cid, n])
    N = len(chunks)
    # drop ultra-common terms (no ranking value, saves size)
    postings = {t: p for t, p in postings.items() if len(p) < N * 0.35}
    avgdl = sum(len(tokens(c["x"])) for c in chunks) / max(N, 1)
    dl = [len(tokens(c["t"])) * 2 + len(tokens(c["x"])) for c in chunks]
    out = {"v": 1, "n": N, "avgdl": round(avgdl, 2), "dl": dl, "chunks": chunks, "post": postings}
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(out, open(a.out, "w"), separators=(",", ":"))
    print(f"pages={len(files)} chunks={N} terms={len(postings)} bytes={os.path.getsize(a.out)}")

if __name__ == "__main__":
    main()
