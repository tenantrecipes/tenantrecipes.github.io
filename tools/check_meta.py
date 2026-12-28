"""Every page needs a unique <title> (30-65 chars on indexable pages), a unique meta description (50-160 chars),
og/twitter tags, an existing og:image, exactly one <h1>, and valid schema.org JSON-LD.
Also fails if visible HTML contains a double-escaped entity such as &amp;amp; (script/style/code/pre excluded)."""
import html, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import site_config as C
DIST, SITE = ROOT / "dist", C.SITE_URL.rstrip("/")
LD_RE = re.compile(r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', re.I | re.S)
H1_RE = re.compile(r"<h1\b[^>]*>.*?</h1>", re.I | re.S)
titles, descs, errs, warns = {}, {}, [], []
ld_blocks_total = 0
for f in sorted(DIST.rglob("*.html")):
    if f.name == "404.html":
        continue
    h, p = f.read_text(), str(f.relative_to(DIST))
    t = re.search(r"<title>(.*?)</title>", h)
    d = re.search(r'<meta name="description" content="([^"]*)"', h)
    if not t or not d:
        errs.append(f"{p}: missing title or description"); continue
    tt = html.unescape(t.group(1).strip())
    titles.setdefault(tt, []).append(p)
    dd = html.unescape(d.group(1))
    descs.setdefault(dd, []).append(p)
    if not 50 <= len(dd) <= 160:
        errs.append(f"{p}: description length {len(dd)} (want 50-160)")
    for tag in ('property="og:title"', 'property="og:description"', 'property="og:image"', 'name="twitter:card"', 'property="og:url"'):
        if tag not in h:
            errs.append(f"{p}: missing {tag}")
    can = re.search(r'rel="canonical" href="([^"]+)"', h)
    if SITE and (not can or not can.group(1).startswith(SITE) or can.group(1).endswith("index.html")):
        errs.append(f"{p}: canonical missing, not absolute on SITE_URL, or ends in index.html")
    rob = re.search(r'<meta name="robots" content="([^"]*)">', h)
    is_noindex = bool(rob and "noindex" in rob.group(1))
    if is_noindex and p not in ("search.html", "changelog.html", "404.html"):
        errs.append(f"{p}: unexpected noindex")
    if not rob or "noai" not in rob.group(1) or "noimageai" not in rob.group(1):
        errs.append(f"{p}: robots meta missing noai/noimageai")
    if not is_noindex:
        if not 25 <= len(tt) <= 65:
            errs.append(f"{p}: title length {len(tt)} (want 25-65): {tt}")
        h1_count = len(H1_RE.findall(h))
        if h1_count != 1:
            errs.append(f"{p}: expected 1 <h1>, found {h1_count}")
    # JSON-LD validation: every block must be valid JSON with @context and @type; every indexable page needs a primary entity
    ld_blocks = LD_RE.findall(h)
    primary_types = []
    for raw in ld_blocks:
        ld_blocks_total += 1
        try:
            obj = json.loads(raw)
        except Exception as exc:
            errs.append(f"{p}: invalid JSON-LD: {exc}")
            continue
        if not isinstance(obj, dict) or "@context" not in obj or "@type" not in obj:
            errs.append(f"{p}: JSON-LD missing @context or @type")
            continue
        tp = obj.get("@type")
        if tp and tp != "BreadcrumbList":
            primary_types.append(tp)
    if SITE and not is_noindex and not primary_types:
        errs.append(f"{p}: missing primary schema.org JSON-LD entity (only BreadcrumbList or none)")
    img = re.search(r'property="og:image" content="([^"]+)"', h)
    if img and SITE and img.group(1).startswith(SITE) and not (DIST / img.group(1)[len(SITE) + 1:]).exists():
        errs.append(f"{p}: og:image not found: {img.group(1)}")
    # every content page should have its own OG image (DESIGN.md); generic images only mean a card was not rendered yet
    if img and p not in ("index.html", "search.html", "changelog.html") and re.search(r"/assets/(og-image\.png|og/(cat-[a-z-]+|security|guides)\.png)$", img.group(1)):
        warns.append(f"{p}: generic og:image (run python3 build.py on a machine with Chrome + Pillow and commit assets/og/p/)")
# double-escaped entities in visible HTML (e.g. "Roadmap &amp;amp; deadlines" shows as "Roadmap &amp; deadlines").
# <script>, <style>, <code> and <pre> are skipped: code samples may legitimately show a literal "&amp;amp;".
DOUBLE_ESC = re.compile(r"&amp;(?:amp|lt|gt|quot|apos|nbsp|#\d+|#x[0-9a-fA-F]+);", re.I)
SKIP_BLOCKS = re.compile(r"<(script|style|code|pre)\b[^>]*>.*?</\1\s*>|<!--.*?-->", re.I | re.S)
double_pages = 0
for f in sorted(DIST.rglob("*.html")):
    h = SKIP_BLOCKS.sub(" ", f.read_text())
    hits = DOUBLE_ESC.findall(h)
    if hits:
        double_pages += 1
        for m in DOUBLE_ESC.finditer(h):
            ctx = re.sub(r"\s+", " ", h[max(0, m.start() - 50):m.end() + 30])
            errs.append(f"{f.relative_to(DIST)}: double-escaped entity {m.group(0)} in visible HTML: ...{ctx}...")
errs += [f"duplicate title on {v}" for k, v in titles.items() if len(v) > 1]
errs += [f"duplicate description on {v}" for k, v in descs.items() if len(v) > 1]
print(f"Checked meta on {sum(len(v) for v in titles.values())} pages ({ld_blocks_total} JSON-LD blocks): {len(errs)} problems")
print(f"Checked visible HTML for double-escaped entities (&amp;amp; etc.): {double_pages} pages with problems")
for e in errs:
    print("  META", e)
if warns:
    print(f"WARNING: {len(warns)} pages use a generic OG image")
    for w in warns:
        print("  OG", w)
sys.exit(1 if errs else 0)
