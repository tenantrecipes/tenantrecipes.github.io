"""Structured facts for the automatic "Faktakort" Open Graph cards.

facts_for(path, dist) reads the page's source data (data/news, data/cyber, data/recipes, data/guides,
data/policies, data/code, data/tools) and, when the built page exists in dist/, its meta description and
small visible labels (reading time). Everything is derived automatically, so new pages get facts
without manual work. Only statements found on the page or in its data are used.
"""
import ast, html, json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTH_NUM = {}
for _i, _m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                         "september", "october", "november", "december"]):
    MONTH_NUM[_m] = _i + 1
    MONTH_NUM[_m[:3]] = _i + 1
MONTH_NUM["sept"] = 9
TICK = chr(96)


def _load_json(p):
    try:
        return json.loads(p.read_text())
    except Exception:
        return None


def _guide_meta(slug):
    for f in sorted((ROOT / "data" / "guides").glob("*.py")):
        try:
            tree = ast.parse(f.read_text())
        except Exception:
            continue
        vals = {}
        for node in tree.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                try:
                    vals[node.targets[0].id] = ast.literal_eval(node.value)
                except Exception:
                    pass
        if vals.get("SLUG") == slug:
            return vals
    return None


def fmt_iso(d):
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", str(d or ""))
    if not m:
        return ""
    y, mo, da = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if not 1 <= mo <= 12:
        return ""
    return "%d %s %d" % (da, MONTHS[mo - 1], y)


def clean(s):
    s = html.unescape(str(s or ""))
    s = re.sub(r"<[^>]+>", " ", s)
    s = s.replace(TICK, "")
    return re.sub(r"\s+", " ", s).strip()


def first_sentence(s, limit=150):
    s = clean(s)
    if not s:
        return ""
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])", s)
    out = parts[0]
    if len(out) < 45 and len(parts) > 1 and len(out) + 1 + len(parts[1]) <= limit:
        out = out + " " + parts[1]
    if len(out) > limit:
        # Prefer a clause that ends at a colon, e.g. "… for unattended workloads".
        ci = out.find(": ")
        if 40 <= ci <= limit:
            return out[:ci]
        cut = out[:limit - 1]
        best = -1
        for sep in [", ", "; "]:
            i = cut.rfind(sep)
            if i >= 60 and i > best:
                best = i
        if best > 0:
            cut = cut[:best]
        elif " " in cut:
            cut = cut[:cut.rfind(" ")]
        out = cut.rstrip(" ,;:.") + "…"
    return out


def _dist_html(dist, path):
    if not dist:
        return ""
    f = pathlib.Path(dist) / path
    try:
        return f.read_text() if f.is_file() else ""
    except Exception:
        return ""


def meta_desc(h):
    m = re.search(r'<meta name="description" content="([^"]*)"', h or "")
    return clean(m.group(1)) if m else ""


def _visible_text(h):
    s = re.sub(r"(?s)<(script|style|svg)[^>]*>.*?</\1>", " ", h or "")
    return clean(s)


def _kev_due(d):
    """KEV due date as written in the CVE notes or summary, e.g. 'due 25 December 2026'. Year inferred from kev_added."""
    texts = [c.get("note", "") for c in d.get("cves", []) if isinstance(c, dict)] + [d.get("summary", "")]
    added = str(d.get("kev_added") or "")
    for t in texts:
        for m in re.finditer(r"\bdue\b([^.;)]{0,40})", t or "", re.I):
            seg = m.group(1)
            dm = re.search(r"\b(\d{1,2})\s+([A-Za-z]+)\.?(?:\s+(\d{4}))?", seg)
            if not dm or dm.group(2).lower() not in MONTH_NUM:
                continue
            day, mon = int(dm.group(1)), MONTH_NUM[dm.group(2).lower()]
            year = dm.group(3)
            if not year and re.match(r"^\d{4}", added):
                ay, am = int(added[:4]), int(added[5:7])
                year = str(ay + 1 if mon < am - 6 else ay)
            if year:
                return "%d %s %s" % (day, MONTHS[mon - 1], year)
    return ""


def _short_fixed(items):
    if not items:
        return ""
    s = clean(items[0])
    s = re.split(r"\s+\(|;\s*", s)[0].strip()
    s = s.replace(" and ", " / ")
    s = s.rstrip(" .,;")
    if len(s) > 28:
        return ""   # too long for the chip: leave the row out rather than show a cut version
    return s


def _split_list(s):
    s = re.sub(r"\s+and\s+", ", ", s)
    return [x.strip(" .") for x in s.split(",") if x.strip(" .")]


def _cap(s):
    s = s.strip()
    return s[:1].upper() + s[1:] if s else s


def _short_item(s, limit=34):
    s = clean(s).strip(" .")
    if len(s) <= limit:
        return s
    cut = s[:limit]
    return (cut[:cut.rfind(" ")] if " " in cut else cut).rstrip(" ,;:") + "…"


BROWSER_HINT = re.compile(r"in your browser|in the browser|locally in your browser|nothing is sent|nothing leaves your (device|browser)|never leaves your browser|runs 100% locally", re.I)


def facts_for(path, dist=None):
    """Return a dict describing the right-hand fact card and the left 'why' line."""
    h = _dist_html(dist, path)
    desc = meta_desc(h)
    seg = path.split("/")[0] if "/" in path else ""
    stem = path[:-5] if path.endswith(".html") else path
    f = {"kind": "site", "why": first_sentence(desc), "items": []}

    if seg == "news" and path.count("/") == 1 and not path.endswith("index.html"):
        d = _load_json(ROOT / "data" / "news" / (stem[5:] + ".json")) or {}
        f["kind"] = "news"
        text = " ".join([d.get("title", ""), d.get("summary", ""), json.dumps(d.get("primary", ""))])
        mc = re.search(r"\bMC\d{6,7}\b", text)
        f["mc"] = mc.group(0) if mc else ""
        f["category"] = d.get("category", "")
        f["published"] = fmt_iso(d.get("date"))
        f["effective"] = fmt_iso(d.get("effective"))
        note = clean(d.get("effective_note", ""))
        f["effective_label"] = "Effective"
        if f["effective"]:
            if re.search(r"week of", note, re.I):
                f["effective_label"] = "Week of"
            elif re.search(r"retire", note + " " + d.get("title", ""), re.I):
                f["effective_label"] = "Retirement"
            elif re.search(r"deadline|due", note, re.I):
                f["effective_label"] = "Deadline"
        f["why"] = first_sentence(d.get("why") or d.get("summary") or desc)
        return f

    if seg == "security" and path.count("/") == 1 and not path.endswith("index.html"):
        d = _load_json(ROOT / "data" / "cyber" / (stem[9:] + ".json"))
        if d:
            f["kind"] = "security"
            f["type"] = d.get("type", "vulnerability")
            f["vendor"] = clean(d.get("vendor", ""))
            f["product"] = clean(d.get("product", ""))
            f["severity"] = clean(d.get("severity", ""))
            f["cves"] = [c.get("id") for c in d.get("cves", []) if isinstance(c, dict) and c.get("id")]
            f["kev"] = bool(d.get("kev_added"))
            f["exploited"] = d.get("exploited") is True
            f["kev_added"] = fmt_iso(d.get("kev_added"))
            f["kev_due"] = _kev_due(d) if f["kev"] else ""
            f["fixed"] = _short_fixed(d.get("fixed") or [])
            f["category"] = clean(d.get("category", ""))
            f["why"] = first_sentence(d.get("impact") or d.get("summary") or desc)
            return f

    if seg == "tools":
        slug = stem[6:]
        d = _load_json(ROOT / "data" / "tools" / (slug + ".json"))
        f["kind"] = "tool"
        if d:
            f["tool_kind"] = d.get("kind", "tool")
            f["browser"] = False
            f["category"] = clean(d.get("category", ""))
            f["cost"] = clean(d.get("cost", ""))
            f["license"] = clean(d.get("license", ""))
            f["vendor"] = clean(d.get("vendor", ""))
            f["why"] = first_sentence(d.get("what") or desc)
            return f
        vis = _visible_text(h)
        browser = bool(BROWSER_HINT.search(desc + " " + vis[:8000])) and path != "tools/index.html"
        f["browser"] = browser
        f["tool_kind"] = "browser" if browser else "site"
        items = []
        m = re.search(r":\s*([^:.]{10,160})\.", desc)
        if m:
            items = _split_list(m.group(1))
        if len(items) < 2:
            m = re.search(r"\b(?:to|for)\s+([^:.]{10,160})\.", desc)
            if m and "," in m.group(1):
                items = _split_list(m.group(1))
        items = [_short_item(_cap(x)) for x in items if 3 <= len(x) <= 60]
        if any(re.search(r"browser|device|sent|http|www", x, re.I) for x in items):
            items = []
        f["items"] = items[:3] if len(items) >= 2 else []
        f["why"] = first_sentence(desc)
        return f

    if seg == "recipes" and not path.endswith("index.html"):
        d = _load_json(ROOT / "data" / "recipes" / (stem[8:] + ".json")) or {}
        f["kind"] = "recipe"
        f["category"] = clean(d.get("category", ""))
        f["steps"] = len(d.get("steps") or [])
        f["pitfalls"] = len(d.get("pitfalls") or [])
        m = re.search(r'class="lvl lvl-time"[^>]*>([^<]+)<', h)
        f["time"] = clean(m.group(1)).replace("Implementation:", "").strip() if m else ""
        f["why"] = first_sentence(d.get("problem") or desc)
        return f

    if seg == "guides" and not path.endswith("index.html"):
        g = _guide_meta(stem[7:]) or {}
        f["kind"] = "guide"
        tier = str(g.get("TIER", "")).strip()
        f["tier"] = {"pillar": "Pillar guide", "technical": "Technical guide"}.get(tier, "")
        f["updated"] = fmt_iso(g.get("UPDATED") or g.get("VERIFIED") or g.get("PUBLISHED"))
        f["why"] = first_sentence(g.get("DESC") or desc)
        return f

    if seg == "policies" and not path.endswith("index.html"):
        d = _load_json(ROOT / "data" / "policies" / (stem[9:] + ".json")) or {}
        f["kind"] = "policy"
        f["type"] = "Checklist" if d.get("type") == "checklist" or "checklist" in stem else "Policy template"
        rv = clean(d.get("review", ""))
        m = re.match(r"^(Every \d+ months|Annually|Yearly)", rv)
        f["review"] = m.group(1) if m else first_sentence(rv, 28)
        fw = d.get("frameworks") or {}
        f["frameworks"] = [n for n, k in [("ISO 27001", "iso"), ("NIST CSF", "csf"), ("CIS Controls", "cis")] if fw.get(k)]
        f["why"] = first_sentence(re.sub(r"\{\{[A-Z_]+\}\}", "your organisation", d.get("purpose", "")) or desc)
        return f

    if seg == "code" and not path.endswith("index.html"):
        d = _load_json(ROOT / "data" / "code" / (stem[5:] + ".json")) or {}
        f["kind"] = "code"
        lang = str(d.get("lang", "")).lower()
        f["lang"] = {"powershell": "PowerShell", "kql": "KQL", "azcli": "Azure CLI", "shell": "Shell", "bicep": "Bicep",
                     "json": "JSON"}.get(lang, lang.upper())
        f["tags"] = [clean(t) for t in (d.get("tags") or [])][:3]
        f["why"] = first_sentence(d.get("summary") or desc)
        return f

    if path.startswith("roadmap/"):
        f["kind"] = "roadmap"
    f["why"] = first_sentence(desc)
    return f


def fingerprint(path, dist=None):
    return json.dumps(facts_for(path, dist), sort_keys=True, ensure_ascii=False)
