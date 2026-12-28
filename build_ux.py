"""Findability & sharing layer (2026-10-30): tags, Start-here cards, recipe toolbars (copy / checklist download),
Done-when, related recipes, back-to-guide links, mid-page newsletter CTA, quick guide and sample newsletter pages,
Open Graph image selection. Everything is computed from the site data at build time."""
import re, json, datetime, sys
from html import escape as E
import site_config as C
import newsletter as NL
import build_trust as T

SITE = C.SITE_URL.rstrip("/")


def esc(s):
    return E(str(s), quote=True)


# ---------------------------------------------------------------- tags
TAG_ORDER = ["Copilot", "Conditional Access", "Identity", "Intune", "Purview & DLP", "Agents", "Licensing",
             "Security", "News / Retirement", "PowerShell & Graph", "Prompts"]
SEC_CATS = {"Conditional Access for AI", "Identity & threat protection", "Purview, DLP & data security for Copilot"}
_CMD = re.compile(r"`[^`]*(?:\b[A-Z][a-z]+-[A-Z][A-Za-z]+\b|graph\.microsoft\.com)[^`]*`")
_DATE = re.compile(r"\b(?:\d{1,2} )?(?:January|February|March|April|May|June|July|August|September|October|November|December)[a-z]* (?:\d{1,2}, )?20\d\d\b|\bweek of \d")


def tags_for(r):
    head = (r["title"] + " " + r["problem"]).lower()
    cat = r["category"]
    t = set()
    if "copilot" in head or cat.startswith("Copilot"):
        t.add("Copilot")
    if cat == "Conditional Access for AI" or "conditional access" in head or r["id"].startswith("ca-"):
        t.add("Conditional Access")
    if cat in ("Identity & threat protection",) or any(k in head for k in ("mfa", "consent", "passkey", "sign-in", "entra", "guest")):
        t.add("Identity")
    if cat == "Intune & devices for AI" or "intune" in head:
        t.add("Intune")
    if cat.startswith("Purview") or any(k in head for k in ("purview", "dlp", "sensitivity label", "oversharing")):
        t.add("Purview & DLP")
    if cat.startswith("Agents") or "agent" in r["title"].lower():
        t.add("Agents")
    if cat == "Licensing & reporting" or "license" in r["title"].lower():
        t.add("Licensing")
    if cat in SEC_CATS or any(k in head for k in ("phishing", "risk", "break-glass", "legacy auth")):
        t.add("Security")
    if "retire" in head or _DATE.search(r["problem"] + " " + r["title"]):
        t.add("News / Retirement")
    if any(_CMD.search(s) for s in r["steps"]):
        t.add("PowerShell & Graph")
    if cat == "Admin prompt templates":
        t.add("Prompts")
    return [x for x in TAG_ORDER if x in t]


def tag_counts(R):
    c = {}
    for r in R:
        for t in tags_for(r):
            c[t] = c.get(t, 0) + 1
    return [(t, c[t]) for t in TAG_ORDER if t in c]


def slim_js(R):
    slim = [{"id": r["id"], "category": r["category"], "title": r["title"], "problem": r["problem"], "steps": r["steps"],
             "v": r.get("last_verified") or "", "n": len(r.get("sources", [])), "tg": tags_for(r), "c": r.get("created") or ""} for r in R]
    return "window.RECIPES=" + json.dumps(slim, ensure_ascii=False) + ";"


# ---------------------------------------------------------------- guides <-> recipes
def guide_refs(guides):
    """recipe id -> list of (guide, phase_no, step_no, phase, step) in guide order."""
    out = {}
    for g in guides:
        for i, ph in enumerate(g.PHASES, 1):
            for j, st in enumerate(ph["steps"], 1):
                for rid in st["rec"]:
                    out.setdefault(rid, []).append((g, i, j, ph, st))
    return out


def anchor(g, i, ph, j=None):
    return f'phase-{i}-{ph["id"]}' + (f"-s{j}" if j else "")


def back_to_guide(rel, r, refs, fallback):
    hits = refs.get(r["id"], [])
    if hits:
        g, i, j, ph, st = hits[0]
        href = f'{rel}guides/{g.SLUG}.html#{anchor(g, i, ph, j)}'
        more = f' <span class="bg-more">(+{len(hits) - 1} more step{"s" if len(hits) > 2 else ""})</span>' if len(hits) > 1 else ""
        return (f'<a class="bg" href="{href}"><span class="bg-k">{T.icon("book")}Part of {esc(g.SHORT)}</span>'
                f'<strong>← Back to the guide: phase {i}, step {i}.{j}: {esc(st["t"])}</strong>{more}</a>')
    g = fallback
    return (f'<a class="bg" href="{rel}guides/{g.SLUG}.html"><span class="bg-k">{T.icon("book")}Pillar guide</span>'
            f'<strong>← See where this fits: {esc(g.SHORT)}</strong></a>')


def related(r, R, refs, n=3):
    """Curated 'related' ids first (data/recipes/<id>.json), then scored by shared tags, category, guide phase and topic cluster."""
    import build_links as BL
    byid = {x["id"]: x for x in R}
    explicit = [byid[i] for i in r.get("related", []) if i in byid][:n]
    mine = set(tags_for(r))
    phases = {(g.SLUG, i) for g, i, j, ph, st in refs.get(r["id"], [])}
    scored = []
    for x in R:
        if x["id"] == r["id"] or x in explicit:
            continue
        s = 2 * len(mine & set(tags_for(x))) + (3 if x["category"] == r["category"] else 0) + BL.score(r, x)
        s += 4 * len(phases & {(g.SLUG, i) for g, i, j, ph, st in refs.get(x["id"], [])})
        if s:
            scored.append((s, x.get("order", 0), x))
    scored.sort(key=lambda t: (-t[0], t[1]))
    return explicit + [x for _, _, x in scored[:n - len(explicit)]]


def related_cards(rel, items):
    return "".join(f'<a class="card" href="{rel}recipes/{x["id"]}.html"><div class="tag">{esc(x["category"])}</div>'
                   f'<h3>{esc(x["title"])}</h3><p class="clamp">{esc(x["problem"])}</p>{T.card_meta(x)}</a>' for x in items)


# Topic tags and optional explicit related slugs for the Related guides section.
# Guides may also set TAGS / RELATED themselves; those are merged with this table.
_GUIDE_TOPICS = {
    "arc-update-manager-weekend-waves": ("azure-arc", "update-manager", "patching"),
    "azure-update-manager-enterprise-patching": ("azure-arc", "update-manager", "patching"),
    "azure-arc-onboarding-enterprise-scale": ("azure-arc", "update-manager", "onboarding"),
    "enterprise-ai-governance": ("ai", "copilot", "governance"),
    "enterprise-ai-service-approval": ("ai", "copilot", "governance", "approval"),
    "secure-copilot-rollout": ("ai", "copilot", "governance"),
    "copilot-license-checks": ("ai", "copilot"),
    "mdca-session-control-unmanaged-devices": ("conditional-access", "defender", "unmanaged-devices", "onedrive", "session-control"),
    "entra-private-access-vpn-replacement": ("conditional-access", "unmanaged-devices", "ztna", "entra"),
    "smtp-auth-basic-retirement": ("exchange", "email", "authentication"),
    "secure-your-website": ("email", "dns", "website", "authentication"),
    "admin-by-request-endpoint-privilege": ("admin-by-request", "privilege", "intune"),
    "admin-by-request-intune-win32-packaging": ("admin-by-request", "privilege", "intune"),
    "windows-11-cis-hardening": ("windows", "hardening", "cis", "intune"),
    "cloud-hardening-adversary-emulation": ("hardening", "entra", "purple-team", "adversary"),
    "purple-team-hybrid-identity": ("purple-team", "hybrid-identity", "adversary"),
    "external-attack-surface-osint": ("osint", "attack-surface"),
    "pivot-lateral-movement-segmented": ("lateral-movement", "purple-team", "adcs"),
    "adcs-hardening-tier0": ("adcs", "tier0", "hardening"),
    "azure-devops-hardening-key-eater": ("azure-devops", "pipelines", "hardening"),
    "patch-azure-devops-server-25h2": ("azure-devops", "patching", "on-premises"),
}
_GUIDE_RELATED = {
    "smtp-auth-basic-retirement": ("secure-your-website",),
    "patch-azure-devops-server-25h2": ("azure-devops-hardening-key-eater",),
}


def guide_tags(g):
    tags = set(_GUIDE_TOPICS.get(g.SLUG, ()))
    tags.update(getattr(g, "TAGS", ()) or ())
    return tags


def _linked_guide_slugs(g):
    slugs = []
    pillar = getattr(g, "PILLAR", None)
    if pillar:
        slugs.append(pillar)
    for ph in getattr(g, "PHASES", []) or []:
        for st in ph.get("steps", []):
            slugs.extend(st.get("guides") or [])
    return slugs


def _recipe_ids(g):
    ids = set()
    for ph in getattr(g, "PHASES", []) or []:
        for st in ph.get("steps", []):
            ids.update(st.get("rec") or [])
    return ids


def related_guides(g, guides, n=4):
    """2–4 related guides: explicit RELATED list first, then step/PILLAR links, then shared tags, recipes and tier."""
    by = {x.SLUG: x for x in guides}
    out, seen = [], set()

    def add(slug):
        x = by.get(slug)
        if x and x.SLUG != g.SLUG and x.SLUG not in seen:
            out.append(x)
            seen.add(x.SLUG)

    for slug in tuple(getattr(g, "RELATED", ()) or ()) + tuple(_GUIDE_RELATED.get(g.SLUG, ())):
        add(slug)
    for slug in _linked_guide_slugs(g):
        add(slug)
    for x in guides:
        if g.SLUG in _linked_guide_slugs(x) or getattr(x, "PILLAR", None) == g.SLUG:
            add(x.SLUG)

    mine, myrecs = guide_tags(g), _recipe_ids(g)
    scored = []
    for x in guides:
        if x.SLUG == g.SLUG or x.SLUG in seen:
            continue
        s = 3 * len(mine & guide_tags(x)) + 2 * len(myrecs & _recipe_ids(x))
        if getattr(x, "TIER", None) == getattr(g, "TIER", None):
            s += 1
        if s >= 2:  # at least one shared tag or recipe; same tier alone is too weak
            scored.append((s, x.PUBLISHED, x.SLUG, x))
    scored.sort(key=lambda t: (-t[0], t[1], t[2]))
    for _, _, _, x in scored:
        if len(out) >= n:
            break
        add(x.SLUG)

    if len(out) < 2:
        for x in sorted((x for x in guides if x.SLUG not in seen and x.SLUG != g.SLUG),
                        key=lambda x: (x.PUBLISHED, x.SLUG), reverse=True):
            add(x.SLUG)
            if len(out) >= 2:
                break
    return out[:n]


def related_guide_cards(rel, items):
    import build_tiers as TR
    return "".join(
        f'<a class="card" href="{rel}guides/{g.SLUG}.html"><div class="tag">{esc(TR.label(TR.guide_tier(g)))}</div>'
        f'<h3>{esc(g.TITLE)}</h3><p class="clamp">{esc(g.SHORT)}</p></a>' for g in items)


def latest_guides(rel, guides, n=6):
    """Homepage box: the N most recently published guides, from GUIDES metadata (not hard-coded)."""
    import build_tiers as TR
    items = sorted(guides, key=lambda g: (g.PUBLISHED, g.SLUG), reverse=True)[:n]
    cards = []
    for g in items:
        t = TR.guide_tier(g)
        cards.append(
            f'<li><article class="nw-card"><p class="nw-m"><span class="nw-c">{esc(TR.label(t))}</span>'
            f'<time datetime="{g.PUBLISHED}">{T.fmt(g.PUBLISHED)}</time></p>'
            f'<h3><a href="{rel}guides/{g.SLUG}.html">{esc(g.TITLE)}</a></h3>'
            f'<p class="nw-s">{esc(g.SHORT)}</p></article></li>')
    return (
        f'<section class="wrap nw-strip" id="latest-guides" aria-labelledby="lg-sh">'
        f'<div class="nw-sh-row"><h2 id="lg-sh">Latest guides</h2>'
        f'<a href="{rel}guides/index.html">All guides →</a></div>'
        f'<ol class="nw-list nw-mini lg-mini">{"".join(cards)}</ol></section>')


def latest_guides_panel(rel, guides, n=6):
    """Compact 'Latest guides' panel for the homepage front, matching the Latest news list."""
    import build_tiers as TR
    items = sorted(guides, key=lambda g: (g.PUBLISHED, g.SLUG), reverse=True)[:n]
    rows = []
    for g in items:
        t = TR.guide_tier(g)
        rows.append(
            f'<li><p class="hm-nw-m"><span class="nw-c">{esc(TR.label(t))}</span>'
            f'<time datetime="{g.PUBLISHED}">{T.fmt(g.PUBLISHED)}</time></p>'
            f'<a href="{rel}guides/{g.SLUG}.html">{esc(g.TITLE)}</a></li>')
    return (f'<aside class="hm-guides" id="latest-guides" aria-labelledby="lg-sh"><div class="nw-sh-row"><h2 id="lg-sh">Latest guides</h2>'
            f'<a href="{rel}guides/index.html">All guides →</a></div>'
            f'<ol class="hm-nw">{"".join(rows)}</ol></aside>')


# ---------------------------------------------------------------- plain-text / markdown checklists
def plain(s):
    return s.replace("`", "")


def recipe_markdown(r):
    url = f'{SITE}/recipes/{r["id"]}.html'
    out = [f'# {r["title"]}', "", f'Source: {url}', f'Verified against Microsoft sources: {r.get("last_verified") or "not yet"}', "",
           "## Problem", r["problem"], "", "## Steps"]
    out += [f"- [ ] {i}. {s}" for i, s in enumerate(r["steps"], 1)]
    if r.get("done_when"):
        out += ["", "## Done when"] + [f"- [ ] {s}" for s in r["done_when"]]
    if r.get("pitfalls"):
        out += ["", "## Pitfalls"] + [f"- {s}" for s in r["pitfalls"]]
    if r.get("troubleshooting"):
        import build_markers as MK
        out += ["", "## Troubleshooting"] + [f"- {MK.ts_text(t, lambda x: x)}" for t in r["troubleshooting"]]
    if r.get("rollback"):
        out += ["", "## Rollback"] + [f"- [ ] {i}. {s}" for i, s in enumerate(r["rollback"], 1)]
    if r.get("tested"):
        out += ["", f'Tested configuration: {r["tested"]["environment"]}, {r["tested"]["date"]}']
    out += ["", "## Sources"] + [f'- {s["title"]}: {s["url"]}' for s in r["sources"]]
    out += ["", f"From {C.SITE_NAME} ({SITE}). Always confirm against the linked sources and test in a pilot first.", ""]
    return "\n".join(out)


def steps_text(r):
    url = f'{SITE}/recipes/{r["id"]}.html'
    t = [r["title"], ""] + [f"{i}. {plain(s)}" for i, s in enumerate(r["steps"], 1)]
    if r.get("done_when"):
        t += ["", "Done when:"] + [f"- {plain(s)}" for s in r["done_when"]]
    return "\n".join(t + ["", url])


def guide_markdown(g):
    out = [f"# {g.TITLE}: checklist", "", f"Source: {SITE}/guides/{g.SLUG}.html", f"Verified: {g.VERIFIED}", ""]
    for i, ph in enumerate(g.PHASES, 1):
        out.append(f'## Phase {i}: {ph["title"]} (about {ph["time"]})')
        out += [f'- [ ] {i}.{j} {st["t"]}: {st["check"]}' for j, st in enumerate(ph["steps"], 1)]
        out.append("")
    out += [f"From {C.SITE_NAME} ({SITE}). Time estimates are our own planning figures.", ""]
    return "\n".join(out)


def _script_text(s):
    return s.replace("</", "<\\/").replace("<!--", "<\\!--")


def toolbar(rel, r):
    """Copy steps / Download checklist / Print. Text is pre-rendered at build time; ui.js only copies it."""
    return (f'<div class="rx" role="group" aria-label="Use this recipe">'
            f'<button class="btn rx-b" type="button" data-copy="rx-steps">{T.icon("list")}<span>Copy steps</span></button>'
            f'<button class="btn rx-b" type="button" data-copy-md="{rel}recipes/checklists/{r["id"]}.md">{T.icon("copy")}<span>Copy Markdown</span></button>'
            f'<a class="btn rx-b" href="{rel}recipes/checklists/{r["id"]}.md" download="{r["id"]}-checklist.md">{T.icon("check")}<span>Download checklist (.md)</span></a>'
            f'<button class="btn rx-b" type="button" data-print="1">{T.icon("book")}<span>Print / save as PDF</span></button>'
            f'<script type="text/plain" id="rx-steps">{_script_text(steps_text(r))}</script></div>')


def done_when(r, step_html):
    if not r.get("done_when"):
        return ""
    lis = "".join(f'<li>{step_html(x)}</li>' for x in r["done_when"])
    return (f'<section id="done" class="co co-ok dw"><p class="co-h">{T.icon("check")}Done when</p>'
            f'<ul class="dw-l">{lis}</ul><p class="fine">Our own completion criteria, derived from the steps above. Check them before you close the change.</p></section>')


def screenshots(r, rel):
    """Optional, real screenshots only (schema: src, alt, caption, date). Nothing is rendered when the list is empty."""
    shots = r.get("screenshots") or []
    if not shots:
        return ""
    def wh(src):
        try:
            from PIL import Image
            import pathlib
            with Image.open(pathlib.Path(__file__).resolve().parent / src) as im:
                return f' width="{im.width}" height="{im.height}"'
        except Exception:
            return ""
    figs = "".join(f'<figure class="shot"><img src="{rel}{esc(s["src"])}" alt="{esc(s["alt"])}"{wh(s["src"])} loading="lazy" decoding="async">'
                   f'<figcaption>{esc(s["caption"])} <span class="fine">Screenshot taken {T.fmt(s["date"])}. Portal labels may have changed since.</span></figcaption></figure>'
                   for s in shots)
    return f'<section class="shots" aria-label="Screenshots">{figs}</section>'


# ---------------------------------------------------------------- newsletter CTA
def news_mid(rel, source):
    return (f'<aside class="nm" aria-label="Newsletter"><div class="nm-t"><p class="nm-h">Get changes like this in your inbox</p>'
            f'<p>The Tenant Recipes Weekly Brief: 3 Microsoft changes, 2 security updates, 1 configuration tip and 1 thing to review in your tenant. 5 minutes, no fluff. '
            f'<a href="{rel}newsletter-sample.html">See a sample issue</a>.</p></div>'
            + NL.render_newsletter_form("mid-" + source, field_id="nm-" + source) + '</aside>')


# ---------------------------------------------------------------- homepage finder + Start here
PROBLEM_IDS = ["ca-production-lockout-mistakes", "intune-devices-stay-noncompliant", "pim-least-privilege-daily-ops"]  # problem-oriented articles


def finder(rel, R, guides, quick, n_sec):
    G1, G2 = guides[0], guides[1]
    chips = "".join(f'<a class="chip" href="?t={E(t.replace(" ", "+"))}#library" data-tag="{esc(t)}">{esc(t)} <span>{n}</span></a>'
                    for t, n in tag_counts(R))
    newest = sorted((r for r in R if r["id"] not in PROBLEM_IDS), key=lambda r: (r.get("created", ""), r.get("updated", "")), reverse=True)[:3]
    new_li = "".join(f'<li><a href="{rel}recipes/{r["id"]}.html">{esc(r["title"])}</a></li>' for r in newest)
    nsteps = lambda g: sum(len(p["steps"]) for p in g.PHASES)
    byid = {r["id"]: r for r in R}
    prob_li = "".join(f'<li><a href="{rel}recipes/{i}.html">{esc(byid[i]["title"])}</a></li>' for i in PROBLEM_IDS if i in byid)
    cards = (
        f'<a class="sh-c sh-1" href="{rel}guides/{G1.SLUG}.html"><span class="sh-k">{T.icon("shield")}Start here · pillar guide</span>'
        f'<strong>Secure Copilot rollout</strong><p>{len(G1.PHASES)} phases, {nsteps(G1)} steps, from licensing to oversharing clean-up and pilot.</p>'
        f'<span class="sh-go">Open the guide {T.icon("arrow")}</span></a>'
        f'<a class="sh-c sh-2" href="{rel}guides/{G2.SLUG}.html"><span class="sh-k">{T.icon("layers")}Pillar guide</span>'
        f'<strong>Windows 11 hardening</strong><p>{len(G2.PHASES)} phases built around the CIS Benchmark and Microsoft security baselines.</p>'
        f'<span class="sh-go">Open the guide {T.icon("arrow")}</span></a>'
        + (f'<div class="sh-c sh-3"><span class="sh-k">{T.icon("alert")}When it breaks</span><ul>{prob_li}</ul>'
           f'<a class="sh-go" href="{rel}?t=Security#library">All security recipes {T.icon("arrow")}</a></div>' if prob_li else "")
        + f'<div class="sh-c sh-4"><span class="sh-k">{T.icon("clock")}Newest recipes</span><ul>{new_li}</ul>'
        f'<a class="sh-go" href="{rel}guides/{quick.SLUG}.html">Quick guide: {esc(quick.SHORT.split(": ", 1)[-1])} {T.icon("arrow")}</a></div>')
    return (f'<section class="fd wrap" id="find" aria-labelledby="fd-k"><p class="sec-k fd-k" id="fd-k">Start here</p><div class="sh">{cards}</div></section>')


def search_bar(rel, R, n_sec):
    """Prominent search + topic filter at the top of the homepage hero, with News/retirements and What's new entry points."""
    news = [t for t, _ in tag_counts(R) if t.lower().startswith("news")]
    chips = "".join(f'<a class="chip" href="?t={E(t.replace(" ", "+"))}#library" data-tag="{esc(t)}">{esc(t)} <span>{n}</span></a>'
                    for t, n in tag_counts(R) if t not in news)
    lead = ""
    if news:
        nt = news[0]
        lead += f'<a class="chip chip-hi" href="{rel}news/index.html">{T.icon("alert")}News &amp; retirements</a>'
    lead += f'<a class="chip chip-hi" href="{rel}changelog/">{T.icon("clock")}What\'s new</a>'
    lead += f'<a class="chip chip-hi" href="{rel}security/index.html#watch">{T.icon("shield")}Vulnerability watch</a>'
    lead += f'<a class="chip chip-hi" href="{rel}tools/index.html">{T.icon("target")}Security tools</a>'
    lead += f'<a class="chip chip-hi" href="{rel}policies/index.html">{T.icon("list")}Policy templates</a>'
    return (f'<div class="hx-find"><form class="fd-s" action="{rel}search/index.html" method="get" role="search">{T.icon("search")}'
            f'<label class="sr" for="fd-q">Search all recipes, guides and security entries</label>'
            f'<input id="fd-q" name="q" type="search" placeholder="Search recipes, CVEs…" data-ph-wide="Search recipes, guides, CVEs and news: e.g. MFA, Citrix, oversharing" autocomplete="off" data-sx>'
            f'<button class="btn p" type="submit">Search</button></form>'
            f'<div class="fd-tags fd-quick" role="navigation" aria-label="Quick links">{lead}</div>'
            f'<div class="fd-tags fd-topics" role="navigation" aria-label="Browse recipes by topic"><span class="fd-l">Topics:</span>{chips}</div></div>')


# ---------------------------------------------------------------- homepage front (2026-11-23 redesign)
def home_search(rel):
    """Compact search in the homepage front: no topic-chip row (those stay on the recipe library)."""
    return (f'<div class="hx-find hm-find"><form class="fd-s" action="{rel}search/index.html" method="get" role="search">{T.icon("search")}'
            f'<label class="sr" for="fd-q">Search all recipes, guides and security entries</label>'
            f'<input id="fd-q" name="q" type="search" placeholder="Search recipes, CVEs…" autocomplete="off" data-sx>'
            f'<button class="btn p" type="submit">Search</button></form></div>')


def home_front(rel, R, guides, quick, CYL, tools, pols, last_verified):
    """Content-first homepage opening: slim cloud-status bar, then Latest news + Latest guides,
    then section counts. No hero copy or hero search (search stays in the header).
    last_verified is kept in the signature because build_site.py passes it; it is not shown here."""
    import pathlib
    import build_news as NW
    import build_status as BST
    import build_aihub as AIH
    n_recipes = len(R)
    n_guides = len(guides) + (1 if quick is not None else 0)
    n_news = len(NW.items(CYL))
    n_expl = sum(1 for e in CYL if e["type"] == "vulnerability" and e.get("exploited"))
    n_code = len(list((pathlib.Path(__file__).resolve().parent / "data" / "code").glob("*.json")))
    n_ai = len(AIH.TRACKS)
    tiles = [
        (f"{rel}#library", n_recipes, "Recipes"),
        (f"{rel}guides/index.html", n_guides, "Guides"),
        (f"{rel}news/index.html", n_news, "News &amp; retirements"),
        (f"{rel}security/index.html#watch", n_expl, "Vulnerability watch"),
        (f"{rel}tools/index.html", len(tools), "Security tools"),
        (f"{rel}policies/index.html", len(pols), "Policy templates"),
        (f"{rel}code/index.html", n_code, "Code library"),
        (f"{rel}ai/index.html", n_ai, "AI reading paths"),
        (f"{rel}status/index.html", None, "Cloud status"),
    ]
    dest = "".join(
        (f'<a class="hm-tile" href="{href}"><strong>{n}</strong><span>{label}</span></a>' if n is not None
         else f'<a class="hm-tile hm-tile-st" href="{href}"><strong>Status</strong><span>{label}</span></a>')
        for href, n, label in tiles)
    _ = last_verified
    # Light editorial news front replaces the old status bar + Latest news / Latest guides panels.
    # The section-count tiles moved into the front as quick-jump pills, so hm-dest is not repeated below.
    return (
        home_editorial(rel, R, guides, quick, CYL, tools, pols)
+ AIH.home_promo(rel)  # Enterprise AI spotlight right after the news front (draft 2026-12-28)
+ home_whats_new("") + free_checks("") + new_guides("", guides)
    )



# ---------------------------------------------------------------- homepage: light editorial news front (draft 2026-12-26)
# Combines the bright, welcoming light look (proposal A) with the editorial news-front layout (v2 proposal 1).
# Everything shown is read from the site data at build time: news (data/news), KEV entries (data/cyber),
# changelog (data/changelog.json), guides and recipes. Nothing is hard-coded.

def _ed_og(url):
    """Path of the Faktakort OG card for a site URL, or None if the card does not exist."""
    import pathlib
    p = url.split("#")[0]
    if p.endswith("/"):
        p += "index.html"
    if not p.endswith(".html"):
        return None
    slug = p[:-5].replace("/", "--")
    root = pathlib.Path(__file__).resolve().parent
    return "assets/og/p/" + slug + ".jpg" if (root / "assets" / "og" / "p" / (slug + ".jpg")).exists() else None


def _ed_short(s, n=190):
    s = " ".join(str(s or "").split())
    if len(s) <= n:
        return s
    cut = s[:n].rsplit(" ", 1)[0].rstrip(",;:.")
    return cut + "\u2026"


def _ed_items(CYL, R, guides):
    """Return (lead, feed[4], alert) dicts with keys url, title, summary, date, label, kind, date_label."""
    import build_news as NW
    import build_tiers as TR
    import build_trust as TT
    allt = NW.items(CYL)
    ms = {v["id"] for v in CYL if "Microsoft" in (v.get("vendor") or "")}
    track = [e for e in allt if e["kind"] == "news" or e["id"] in ms]

    def from_news(e):
        if e["kind"] == "vuln":
            lab = "Security \u00b7 CISA KEV" if e.get("kev") else "Security"
            dl = ("Added to CISA KEV " if e.get("kev") else "Published ") + T.fmt(e["date"])
            kind = "kev"
        else:
            lab = "News \u00b7 " + e["category"]
            dl = T.fmt(e["date"])
            kind = "news"
        return {"url": e["u"], "title": e["title"], "summary": e.get("summary") or "", "date": e["date"],
                "label": lab, "kind": kind, "date_label": dl}

    lead = from_news(track[0]) if track else None
    used = {lead["url"]} if lead else set()

    # Latest exploited vulnerability (CISA KEV first), for the alert strip and the security slot in the feed.
    kev = [e for e in allt if e["kind"] == "vuln"]
    kev.sort(key=lambda e: (bool(e.get("kev")), e["date"]), reverse=True)
    alert = from_news(kev[0]) if kev else None

    feed = []
    nxt = next((e for e in track[1:] if e["u"] not in used), None)
    if nxt:
        feed.append(from_news(nxt)); used.add(nxt["u"])
    # Prefer a KEV entry that is not already the alert-strip headline, so the strip and the feed do not repeat.
    k = next((e for e in kev if e["u"] not in used and (not alert or e["u"] != alert["url"])), None)         or next((e for e in kev if e["u"] not in used), None)
    if k:
        feed.append(from_news(k)); used.add(k["u"])

    tool = None
    for x in TT._changelog_sorted():
        u = x.get("url") or ""
        if (x.get("type") or "").lower() in ("tool", "tools") and u.startswith("tools/") and u not in ("tools/index.html",) and u not in used:
            tool = {"url": u, "title": TT._wn_title(x), "summary": TT._wn_blurb(x), "date": x["date"],
                    "label": "Free tool", "kind": "tool", "date_label": T.fmt(x["date"])}
            break
    if tool:
        feed.append(tool); used.add(tool["url"])

    cands = []
    if guides:
        g = sorted(guides, key=lambda g: (g.PUBLISHED, g.SLUG), reverse=True)[0]
        cands.append({"url": "guides/" + g.SLUG + ".html", "title": g.TITLE, "summary": g.DESC, "date": g.PUBLISHED,
                      "label": TR.label(TR.guide_tier(g)), "kind": "guide", "date_label": T.fmt(g.PUBLISHED)})
    if R:
        r = sorted(R, key=lambda r: (r.get("updated") or r.get("created") or "", r["id"]), reverse=True)[0]
        d = r.get("updated") or r.get("created") or ""
        cands.append({"url": "recipes/" + r["id"] + ".html", "title": r["title"], "summary": r.get("problem") or "",
                      "date": d, "label": "Recipe \u00b7 " + r["category"], "kind": "recipe",
                      "date_label": ("Updated " if r.get("updated") else "") + T.fmt(d) if d else ""})
    cands = [c for c in cands if c["url"] not in used]
    cands.sort(key=lambda c: c["date"], reverse=True)
    if cands:
        feed.append(cands[0]); used.add(cands[0]["url"])

    # Fill up to 4 from the Microsoft news track if a slot was empty.
    for e in track:
        if len(feed) >= 4:
            break
        if e["u"] not in used:
            feed.append(from_news(e)); used.add(e["u"])
    return lead, feed[:4], alert


def home_editorial(rel, R, guides, quick, CYL, tools, pols):
    import pathlib
    import build_news as NW
    import build_status as BST
    import build_aihub as AIH
    lead, feed, alert = _ed_items(CYL, R, guides)
    arrow = ('<svg class="ef-ar" viewBox="0 0 20 20" aria-hidden="true" focusable="false">'
             '<path d="M4 10h11M10.5 5.5L15 10l-4.5 4.5"/></svg>')

    strip = ""
    if alert:
        kev_tag = "CISA KEV" if alert["label"].endswith("KEV") else "Security alert"
        strip = (f'<a class="ef-alert-a" href="{rel}{esc(alert["url"])}"><span class="ef-alert-k">'
                 f'<svg class="ef-bolt" viewBox="0 0 20 20" aria-hidden="true" focusable="false"><path d="M11 2L4 11h5l-1 7 7-9h-5z"/></svg>'
                 f'{kev_tag}</span><span class="ef-alert-t">{esc(alert["title"])}</span>'
                 f'<span class="ef-alert-d">{esc(alert["date_label"])}</span>{arrow}</a>')
    top = (f'<div class="ef-strip"><div class="ef-w ef-strip-in">{strip}'
           f'<span class="ef-status">{BST.pill(rel)}</span></div></div>')

    lead_html = ""
    if lead:
        img = _ed_og(lead["url"])
        pic = (f'<a class="ef-lead-img" href="{rel}{esc(lead["url"])}" tabindex="-1" aria-hidden="true">'
               f'<img src="{rel}{img}" alt="" width="1200" height="630" fetchpriority="high" decoding="async"></a>') if img else ""
        lead_html = (f'<article class="ef-lead">{pic}<div class="ef-lead-b">'
                     f'<p class="ef-meta"><span class="ef-tag ef-k-{lead["kind"]}">{esc(lead["label"])}</span>'
                     f'<time datetime="{esc(lead["date"])}">{esc(lead["date_label"])}</time></p>'
                     f'<h2 id="ef-lead-h" class="ef-lead-h"><a href="{rel}{esc(lead["url"])}">{esc(lead["title"])}</a></h2>'
                     f'<p class="ef-lead-d">{esc(_ed_short(lead["summary"], 230))}</p>'
                     f'<a class="ef-more" href="{rel}{esc(lead["url"])}">Read the full story {arrow}</a>'
                     f'</div></article>')

    lis = ""
    for f in feed:
        img = _ed_og(f["url"])
        th = (f'<span class="ef-thumb"><img src="{rel}{img}" alt="" width="1200" height="630" decoding="async"></span>') if img else '<span class="ef-thumb"></span>'
        tm = f'<time datetime="{esc(f["date"])}">{esc(f["date_label"])}</time>' if f["date"] else ""
        lis += (f'<li><a class="ef-fi" href="{rel}{esc(f["url"])}">{th}<span class="ef-ft">'
                f'<span class="ef-meta"><span class="ef-tag ef-k-{f["kind"]}">{esc(f["label"])}</span>{tm}</span>'
                f'<b>{esc(f["title"])}</b></span></a></li>')
    n_news = len(NW.items(CYL))
    rail = (f'<aside class="ef-rail" aria-labelledby="ef-rail-h"><div class="ef-rail-sh">'
            f'<h2 id="ef-rail-h">Latest &amp; must-read</h2><a href="{rel}news/index.html">All {n_news} news &amp; retirements {arrow}</a></div>'
            f'<ol class="ef-feed">{lis}</ol></aside>')

    n_guides = len(guides) + (1 if quick is not None else 0)
    n_expl = sum(1 for e in CYL if e["type"] == "vulnerability" and e.get("exploited"))
    n_code = len(list((pathlib.Path(__file__).resolve().parent / "data" / "code").glob("*.json")))
    pills = [
        (f"{rel}#library", len(R), "Recipes"),
        (f"{rel}guides/index.html", n_guides, "Guides"),
        (f"{rel}news/index.html", n_news, "News &amp; retirements"),
        (f"{rel}security/index.html#watch", n_expl, "Vulnerability watch"),
        (f"{rel}tools/index.html", len(tools), "Security tools"),
        (f"{rel}policies/index.html", len(pols), "Policy templates"),
        (f"{rel}code/index.html", n_code, "Code library"),
        (f"{rel}ai/index.html", len(AIH.TRACKS), "AI reading paths"),
    ]
    pill_html = "".join(f'<li><a class="ef-pill" href="{h}"><b>{n}</b> {lab}</a></li>' for h, n, lab in pills)
    bar = (f'<div class="ef-w ef-bar">'
           f'<form class="ef-search fd-s" action="{rel}search/index.html" method="get" role="search">{T.icon("search")}'
           f'<label class="sr" for="ef-q">Search all recipes, guides, vulnerabilities, news and tools</label>'
           f'<input id="ef-q" name="q" type="search" placeholder="Search recipes, guides, CVEs, news and tools\u2026" autocomplete="off" data-sx>'
           f'<button class="btn p" type="submit">Search</button></form>'
           f'<a class="ef-nl" href="{rel}newsletter.html"><span class="ef-nl-i" aria-hidden="true">'
           f'<svg viewBox="0 0 20 20" focusable="false"><rect x="2.5" y="4.5" width="15" height="11" rx="2"/><path d="M3 6l7 5 7-5"/></svg></span>'
           f'<span class="ef-nl-t"><b>Weekly Brief</b><span>Free \u00b7 Every Thursday</span></span>'
           f'<span class="ef-nl-go">Subscribe {arrow}</span></a>'
           f'</div>'
           f'<nav class="ef-w ef-pills" aria-label="Site sections"><ul>{pill_html}</ul></nav>')

    return (f'<section class="ef" aria-labelledby="ef-lead-h">'
            f'<h1 class="sr">Tenant Recipes: practical Microsoft 365 fixes, ready to use</h1>'
            f'<div class="ef-bg" aria-hidden="true"></div>'
            f'{top}'
            f'<div class="ef-w ef-intro"><p class="ef-eyebrow"><span class="ef-dot" aria-hidden="true"></span>Fact-checked for Microsoft 365 admins</p></div>'
            f'{bar}'
            f'<div class="ef-w ef-grid">{lead_html}{rail}</div>'
            f'</section>')


# ---------------------------------------------------------------- homepage: "New on Tenant Recipes" (draft 2026-12-24)
HOME_WN_N = 4   # changelog entries shown in the homepage strip


def home_whats_new(rel):
    """Homepage strip 'New on Tenant Recipes': the newest HOME_WN_N entries of data/changelog.json, the same source as
    the header What's new bar, /changelog/ and the search index. Adding an entry at the top of data/changelog.json
    therefore updates the header, /changelog/ and the homepage together at the next build."""
    items = T._changelog_sorted()[:HOME_WN_N]
    if not items:
        return ""
    lis = ""
    for x in items:
        ty = (x.get("type") or "Site").strip()
        k = ty.lower() if ty.lower() in T.WN_TYPES else "site"
        when = T.fmt(x["date"]).rsplit(" ", 1)[0]
        href = rel + (x.get("url") or f'changelog/index.html#d-{x["date"]}')
        lis += (f'<li><a class="hn-a" href="{esc(href)}"><span class="hn-m">'
                f'<time datetime="{T._wn_iso(x["date"], x.get("time"))}">{esc(when)}</time>'
                f'<span class="wn-k wn-{k}">{esc(ty)}</span></span>'
                f'<b>{esc(T._wn_title(x))}</b><span class="hn-d">{esc(T._wn_blurb(x))}</span>'
                f'<span class="hn-go">Open {T.icon("arrow")}</span></a></li>')
    return (f'<section class="wrap hn" id="new-on-site" aria-labelledby="hn-h">'
            f'<div class="nw-sh-row hn-sh"><div><p class="sec-k">{T.icon("clock")}What\'s new</p>'
            f'<h2 id="hn-h">New on Tenant Recipes</h2></div>'
            f'<a href="{rel}changelog/index.html">All updates and the full changelog →</a></div>'
            f'<ol class="hn-l">{lis}</ol></section>')


# ---------------------------------------------------------------- homepage: free checks + new guides (draft 2026-12-14)
FREE_CHECKS = [
    # (path, tag, title, description, button, icon, is_new)
    ("tools/security-check/", "Domain &amp; email", "Domain &amp; Microsoft 365 security check",
     "Enter a domain and get a graded report on its public email and DNS records: SPF, DKIM, DMARC, MTA-STS, TLS-RPT and more, "
     "plus Microsoft 365 records. Every finding has a fix.", "Run the check", "shield", True),
    ("tools/website-security-check/", "Website", "Website security headers &amp; TLS check",
     "Check how a website's public start page is protected: HTTPS and the http to https redirect, HSTS, "
     "Content-Security-Policy, cookie flags and other security headers.", "Check a website", "target", True),
    ("tools/m365-self-assessment/", "Microsoft 365", "Microsoft 365 security self-assessment",
     "Answer 31 yes/no/not-sure questions on identity, devices, email, data and Copilot, and logging. "
     "You get a score per area and a prioritised action list with guide links.", "Start the assessment", "list", True),
    ("tools/mail-dns-checker.html", "Domain &amp; email", "Mail DNS checker",
     "A simpler check of a domain's mail records: MX, SPF lookups, DMARC, Microsoft 365 DKIM, MTA-STS, TLS-RPT and CAA, "
     "graded in your browser.", "Open the checker", "check", False),
]


# Homepage: browser-only admin tools added 24 Dec 2026 (path, short name). Shown as compact links under the free checks.
ADMIN_TOOLS = [
    ("tools/conditional-access-check/", "Conditional Access policy check"),
    ("tools/copilot-readiness-check/", "Copilot &amp; M365 oversharing readiness check"),
    ("tools/config-generator.html", "Configuration Generator &amp; CA Policy Builder"),
    ("tools/security-checker.html", "Security Configuration Checker"),
    ("tools/graph-permissions.html", "Graph Permission Explorer"),
    ("tools/azure-naming.html", "Azure Resource Naming Generator"),
    ("tools/json-formatter.html", "JSON Formatter"),
    ("tools/json-diff.html", "JSON Diff"),
    ("tools/jwt-decoder.html", "JWT, Base64 &amp; GUID Inspector"),
    ("tools/powershell-builder.html", "PowerShell &amp; Graph Builder"),
    ("tools/license-calculator.html", "M365 License Calculator"),
]
ADMIN_MORE = [
    ("roadmap/index.html", "Roadmap &amp; deadlines"),
    ("recipes/index.html", "Recipes overview"),
    ("saved.html", "Saved articles"),
]


def admin_tools(rel):
    """Compact row of links to the browser-only admin tools, plus Roadmap, Recipes overview and Saved."""
    pills = "".join(f'<li><a class="fc-pill" href="{rel}{p}">{n}</a></li>' for p, n in ADMIN_TOOLS)
    return (f'<div class="fc-admin" id="admin-tools"><div class="fc-admin-h">'
            f'<h3>{T.icon("monitor")}New admin tools <span class="fc-new">New</span></h3>'
            f'<p>Generators, checkers and inspectors for Microsoft 365 and Azure admins. They run only in your browser: nothing you type is sent anywhere.</p></div>'
            f'<ul class="fc-pills">{pills}</ul>'
            f'<p class="fc-more"><span>Also new:</span>' + "".join('<a href="' + rel + p + '">' + n + ' →</a>' for p, n in ADMIN_MORE) +
            f'<a class="fc-more-all" href="{rel}tools/#interactive">All tools →</a></p></div>')


def free_checks(rel):
    """Homepage section: the interactive checks that run on the site itself. No mention of email reports (feature is off)."""
    cards = []
    for path, tag, title, desc, btn, ic, is_new in FREE_CHECKS:
        new = '<span class="fc-new">New</span>' if is_new else ""
        cards.append(
            f'<article class="card fc-card"><div class="fc-top"><span class="card-i">{T.icon(ic)}</span>' 
            f'<div class="tag">{tag}</div>{new}</div>'
            f'<h3><a href="{rel}{path}">{title}</a></h3><p>{desc}</p>'
            f'<a class="btn p fc-btn" href="{rel}{path}">{btn} {T.icon("arrow")}</a></article>')
    return (f'<section class="wrap fc" id="free-checks" aria-labelledby="fc-h">'
            f'<div class="nw-sh-row fc-sh"><div><p class="sec-k">Free checks · run on this site</p>'
            f'<h2 id="fc-h">Check your domain, website and Microsoft 365 security, or use the new admin tools</h2></div>'
            f'<a href="{rel}tools/#interactive">All interactive tools →</a></div>'
            f'<div class="fc-grid">{ "".join(cards)}</div>'
            + admin_tools(rel) + '</section>')


def new_guides(rel, guides):
    """Homepage 'New guides': every guide whose PUBLISHED date equals the newest PUBLISHED date (from guide data)."""
    if not guides:
        return ""
    newest = max(g.PUBLISHED for g in guides)
    items = sorted((g for g in guides if g.PUBLISHED == newest), key=lambda g: g.SHORT.lower())
    lis = "".join(
        f'<li><a href="{rel}guides/{g.SLUG}.html" title="{esc(g.TITLE)}">{esc(g.SHORT)}</a></li>' for g in items)
    n = len(items)
    label = f'{n} guide{"s" if n != 1 else ""} published {T.fmt(newest)}'
    return (f'<section class="wrap ng" id="new-guides" aria-labelledby="ng-h"><span id="latest-guides" class="ef-anchor" aria-hidden="true"></span>'
            f'<div class="nw-sh-row"><div><h2 id="ng-h">New guides</h2>'
            f'<p class="ng-sub"><time datetime="{newest}">{label}</time></p></div>'
            f'<a href="{rel}guides/index.html">All guides →</a></div>'
            f'<ul class="ng-list">{lis}</ul></section>')


# ---------------------------------------------------------------- quick guide page
def quick_body(rel, Q, RID, page_signup):
    import build_history as HI
    def srcs(keys):
        return "".join(f'<li><a href="{E(Q.S[k][1])}">{esc(Q.S[k][0])}</a></li>' for k in keys)

    def recs(ids):
        return "".join(f'<a class="gd-chip" href="{rel}recipes/{i}.html">{esc(RID[i]["title"])}</a>' for i in ids)
    items = ""
    for n, c in enumerate(Q.CHECKS, 1):
        items += (f'<li class="qg-i" id="check-{n}"><span class="qg-n">{n}</span><div><h2>{esc(c["t"])}</h2><p>{esc(c["why"])}</p>'
                  f'<p class="qg-c"><strong>Check:</strong> {esc(c["check"])}</p><div class="gd-recs">{recs(c["rec"])}</div>'
                  f'<details class="gd-src"><summary>Microsoft sources ({len(c["src"])})</summary><ul>{srcs(c["src"])}</ul></details></div></li>')
    th = Q.THEN
    allsrc = []
    for c in Q.CHECKS + [th]:
        for k in c["src"]:
            if k not in allsrc:
                allsrc.append(k)
    pdf = f"{rel}downloads/{Q.SLUG}.pdf"
    return (T.page_hero(rel, T.crumbs_dark(rel, f"guides/{Q.SLUG}.html", [("Home", rel + "index.html"), ("Guides", rel + "guides/index.html"), ("Quick guide", None)]),
                        f'<a class="tier tier-technical" href="{rel}guides/index.html#tier-technical">Technical guide</a> {T.icon("check")}Quick guide · 1 page', esc(Q.TITLE),
                        "A pre-flight check you can run in an afternoon. Each item links to the Microsoft Learn page it was checked against "
                        "and to our hands-on recipe.",
                        T.chip("check", f"Verified {T.fmt(Q.VERIFIED)}") + T.chip("link", f"{len(allsrc)} Microsoft sources") + T.chip("list", "Printable PDF"), kind="page")
            + f'<main class="wrap pg"><article class="doc qg">'
            + HI.sources_top([(Q.S[k][0], Q.S[k][1], "") for k in allsrc], "Sources", note="Every check below was compared with these Microsoft Learn pages.") +
            f'<div class="rx"><a class="btn p rx-b" href="{pdf}" download>{T.icon("book")}<span>Download the 1-page PDF</span></a>'
            f'<button class="btn rx-b" type="button" data-print="1">{T.icon("list")}<span>Print</span></button></div>'
            f'<ol class="qg-l">{items}</ol>'
            f'<section class="co co-info"><p class="co-h">{T.icon("arrow")}{esc(th["t"])}</p><p>{esc(th["text"])}</p><div class="gd-recs">{recs(th["rec"])}</div></section>'
            + news_mid(rel, "quick-" + Q.SLUG) + T.author_box(rel)
            + T.article_end(HI.dates_bar(Q.PUBLISHED, getattr(Q, "UPDATED", None) or Q.VERIFIED, Q.VERIFIED))
            + HI.history_html(f"guides/{Q.SLUG}.html", Q.PUBLISHED, getattr(Q, "UPDATED", None) or Q.VERIFIED, Q.VERIFIED, getattr(Q, "HISTORY", ())) +
            f'<section class="vs" id="verified"><h2>Verification &amp; corrections</h2><p class="fine">Every item was checked against these Microsoft Learn pages on '
            f'<strong>{T.fmt(Q.VERIFIED)}</strong>. The wording is ours: always confirm against the source before you act.</p>'
            f'<ul class="vs-l">{srcs(allsrc)}</ul><div class="vs-f"><p>Spotted something wrong or outdated?</p>'
            f'{T.report_link(f"guides/{Q.SLUG}.html", Q.TITLE, "rp btn", rel)}</div></section>'
            f'<p>Want the full picture? Read <a href="{rel}guides/secure-copilot-rollout.html">the secure Copilot rollout guide</a>.</p>'
            f'</article></main>' + page_signup)


# ---------------------------------------------------------------- sample newsletter issue
def sample_issue_body(rel, R, CY, guides, NEWS=()):
    """A clearly labelled example issue in the fixed Weekly Brief format (NEWSLETTER.md), assembled only from pages
    already published (and fact-checked) on the site: 3 Microsoft changes, 2 security updates, 1 tip, 1 thing to review."""
    rid = {r["id"]: r for r in R}
    changes = [("news/" + n["id"] + ".html", n["title"], n["summary"], (n.get("todo") or [""])[0])
               for n in sorted(NEWS, key=lambda n: (n.get("date", ""), n["id"]), reverse=True)]
    if len(changes) < 3:
        news = sorted([r for r in R if "News / Retirement" in tags_for(r)], key=lambda r: (r.get("created", ""), r["id"]), reverse=True)
        changes += [("recipes/" + r["id"] + ".html", r["title"], r["problem"], "") for r in news]
    changes = changes[:3]
    vulns = sorted([e for e in CY if e["type"] == "vulnerability" and e.get("exploited")],
                   key=lambda e: (e.get("vendor") == "Microsoft", e.get("kev_added") or e.get("advisory_date") or ""), reverse=True)[:2]
    tip = rid.get("ca-break-glass") or R[0]
    review = rid.get("pim-least-privilege-daily-ops") or rid.get("purview-audit-copilot") or R[-1]
    first = lambda t: (t.split(". ")[0].rstrip(".") + ".") if t else ""
    def li(href, title, text, label="", action=""):
        act = f' <strong>{label}</strong> {esc(action)}' if action else ""
        return f'<li><a href="{href}"><strong>{esc(title)}</strong></a> {esc(first(text))}{act}</li>'
    return (T.page_hero(rel, T.crumbs_dark(rel, "newsletter-sample.html", [("Home", rel + "index.html"), ("Newsletter", rel + "newsletter.html"), ("Sample issue", None)]),
                        "Newsletter · example", "What the Weekly Brief looks like",
                        "A sample issue in the fixed weekly format, assembled from pages already published on this site, so you can see it before you subscribe.", kind="page")
            + '<main class="wrap pg"><article class="doc nl">'
            '<p class="nl-flag" role="note"><strong>Example issue.</strong> This page shows the format only. It was not sent to anyone, '
            'and every item links to a fact-checked page on Tenant Recipes, where you will find the Microsoft or vendor sources.</p>'
            f'<div class="nl-mail"><p class="nl-meta">From: Tenant Recipes · Subject: <strong>The Tenant Recipes Weekly Brief</strong> · 5-minute read</p>'
            '<h2>3 Microsoft changes you should know</h2><ol>'
            + "".join(li(rel + u, t, s, "Do:", d) for u, t, s, d in changes) + '</ol>'
            + ('<h2>2 security updates worth investigating</h2><ol>'
               + "".join(li(f'{rel}security/{e["id"]}.html', e["title"], e["summary"], "Check first:", first(e.get("action") or "")) for e in vulns) + '</ol>' if vulns else "")
            + f'<h2>1 practical configuration tip</h2><p><a href="{rel}recipes/{tip["id"]}.html"><strong>{esc(tip["title"])}</strong></a>. {esc(tip["problem"])} '
            'The recipe has the steps, a check that it worked and the rollback.</p>'
            f'<h2>1 thing to review in your tenant</h2><p><a href="{rel}recipes/{review["id"]}.html"><strong>{esc(review["title"])}</strong></a>. {esc(first(review["problem"]))}</p>'
            '<p class="fine">You get this because you subscribed on tenantrecipes.com. One click to unsubscribe in every real issue.</p></div>'
            '</article></main>')


# ---------------------------------------------------------------- Open Graph image per page
OG_CATS = {
    "Copilot rollout & governance": "copilot", "Conditional Access for AI": "conditional-access", "Intune & devices for AI": "intune",
    "Purview, DLP & data security for Copilot": "purview", "Identity & threat protection": "identity",
    "Agents & Copilot Studio governance": "agents", "Licensing & reporting": "licensing", "Admin prompt templates": "prompts",
}


# Per-page override: exact page path -> (image under assets/, alt text). Images are made by tools/make_shareables.py (og_specs).
OG_PAGES = {
    "code/ca-policy-generator.html": ("og/tool-ca-policy-generator.png", "Tenant Recipes: Conditional Access Policy Generator, Graph JSON and PowerShell, report-only by default"),
    "tools/mail-dns-checker.html": ("og/tool-mail-dns-checker.png", "Tenant Recipes: Mail DNS Checker for SPF, DKIM, DMARC, MTA-STS and CAA, graded A to F"),
}


def og_image(path, RID):
    """Return (file under assets/, alt text)."""
    if path in OG_PAGES:
        return OG_PAGES[path]
    if path.startswith("recipes/"):
        r = RID.get(path[8:-5])
        if r:
            return f'og/cat-{OG_CATS.get(r["category"], "copilot")}.png', f'Tenant Recipes: {r["category"]}'
    if path.startswith("guides/secure-copilot-rollout"):
        return "og/guide-secure-copilot-rollout.png", "Tenant Recipes guide: secure Copilot rollout"
    if path.startswith("guides/windows-11-cis-hardening"):
        return "og/guide-windows-11-cis-hardening.png", "Tenant Recipes guide: Windows 11 hardening with the CIS Benchmark"
    if path.startswith("guides/cloud-hardening-adversary-emulation"):
        return "og/guide-cloud-hardening-adversary-emulation.png", "Tenant Recipes guide: cloud hardening under attack simulation"
    if path.startswith("guides/azure-update-manager-enterprise-patching"):
        return "og/guide-azure-update-manager-enterprise-patching.png", "Tenant Recipes guide: Azure Update Manager at enterprise scale"
    if path.startswith("guides/azure-arc-onboarding-enterprise-scale"):
        return "og/guide-azure-arc-onboarding-enterprise-scale.png", "Tenant Recipes guide: Azure Arc onboarding at enterprise scale"
    if path.startswith("guides/admin-by-request-endpoint-privilege"):
        return "og/guide-admin-by-request-endpoint-privilege.png", "Tenant Recipes guide: remove local admin rights with Admin By Request"
    if path.startswith("guides/entra-private-access-vpn-replacement"):
        return "og/guide-entra-private-access-vpn-replacement.png", "Tenant Recipes guide: replace VPN with Entra Private Access"
    if path.startswith("guides/adcs-hardening-tier0"):
        return "og/guide-adcs-hardening-tier0.png", "Tenant Recipes guide: harden AD CS as Tier 0"
    if path.startswith("guides/purple-team-hybrid-identity"):
        return "og/guide-purple-team-hybrid-identity.png", "Tenant Recipes guide: internal purple team to hybrid identity"
    if path.startswith("guides/external-attack-surface-osint"):
        return "og/guide-external-attack-surface-osint.png", "Tenant Recipes guide: map your external attack surface"
    if path.startswith("guides/admin-by-request-intune-win32-packaging"):
        return "og/guide-admin-by-request-intune-win32-packaging.png", "Tenant Recipes guide: package Admin By Request for Intune"
    if path.startswith("guides/copilot-license-checks"):
        return "og/quick-copilot-license-checks.png", "Tenant Recipes quick guide: 5 checks before Copilot licenses"
    if path.startswith("guides/"):
        return "og/guides.png", "Tenant Recipes guides"
    if path.startswith("security/"):
        return "og/security.png", "Tenant Recipes security: vulnerability watch and hardening"
    if path.startswith("newsletter"):
        return "og/newsletter.png", "The Tenant Recipes Weekly Brief"
    return "og-image.png", f"{C.SITE_NAME}: {C.SITE_TAGLINE}"


# ---------------------------------------------------------------- automatic per-page OG images
# Pages whose og_image() is only a generic section/category/default image get their own card
# (title + content type, site brand), made by tools/make_page_og.py and committed under assets/og/p/.
# Hand-made images (OG_PAGES, guide-*, quick guide, newsletter, home page) always win.
import hashlib as _hl, json as _json, pathlib as _pl, re as _re
_OG_GENERIC = _re.compile(r"^(og-image\.png|og/(cat-[a-z-]+|security|guides)\.png)$")
_OG_DIR = _pl.Path(__file__).resolve().parent / "assets" / "og" / "p"
OG_AUTO_VERSION = "3-faktakort"   # bump to regenerate every auto card after a template change
OG_AUTO = {}            # path -> spec, filled during the build, written to .cache/og-pages.json
_OG_SECTIONS = {  # first path segment -> (label for a page, label for the section index, accent colour)
    "guides": ("Guide", "Guides", "#1f7bff"), "tools": ("Tool", "Tools", "#0f7a4f"), "code": ("Code", "Code Library", "#7a4dff"),
    "recipes": ("Recipe", "Recipes", "#1f7bff"), "security": ("Security", "Security", "#b3261e"), "policies": ("Policy", "Policies", "#0b6e99"),
    "news": ("News", "News", "#e39a1f"), "status": ("Status", "Status", "#0b6e99"), "author": ("About", "About", "#5b2c6f"),
    "contact": ("Contact", "Contact", "#5b2c6f"), "changelog": ("What's new", "What's new", "#e39a1f"), "search": ("Search", "Search", "#1f7bff"), "links": ("Links", "Admin links", "#1f6feb"), "ai": ("Enterprise AI", "Enterprise AI", "#7a4dff"), "ignite": ("Ignite 2026", "Ignite 2026", "#c40068"),
}


def og_auto_slug(path):
    return path[:-5].replace("/", "--")


def og_auto_hash(spec):
    parts = [OG_AUTO_VERSION, spec["kicker"], spec["title"], spec["accent"]]
    if spec.get("theme"):
        parts.append(spec["theme"])
    # Faktakort facts (tools/og_facts.py) from the source data, so a changed date, CVE or fact redraws the card.
    # dist is not read here: it may not exist yet while pages are written, and the hash must be stable.
    try:
        sys.path.insert(0, str(_pl.Path(__file__).resolve().parent / "tools"))
        import og_facts as _ogf
        parts.append(_ogf.fingerprint(spec["path"], None))
    except Exception:
        pass
    return _hl.sha256(_json.dumps(parts).encode()).hexdigest()[:16]


def _ignite_news(path):
    """Return the news dict if this page is a news item tagged ignite, else None."""
    if not path.startswith("news/") or not path.endswith(".html") or path.count("/") != 1:
        return None
    f = _pl.Path(__file__).resolve().parent / "data" / "news" / f"{path[5:-5]}.json"
    if not f.exists():
        return None
    try:
        e = _json.loads(f.read_text())
    except Exception:
        return None
    if e.get("ignite") is True or e.get("ignite") == "true":
        return e
    return None


def _og_manifest():
    f = _OG_DIR / "manifest.json"
    return _json.loads(f.read_text()) if f.exists() else {}


def og_for(path, RID, title):
    """og_image() plus the automatic per-page card when only a generic image exists. Returns (file under assets/, alt)."""
    f, alt = og_image(path, RID)
    if path == "index.html" or not _OG_GENERIC.match(f):
        return f, alt
    t = title.split(" | ")[0].strip()
    seg = path.split("/")[0] if "/" in path else ""
    lab, idx_lab, accent = _OG_SECTIONS.get(seg, (C.SITE_NAME, C.SITE_NAME, "#7a4dff"))
    kicker = idx_lab if path.endswith("index.html") else lab
    if seg == "recipes" and path[8:-5] in RID:
        cat = RID[path[8:-5]]["category"]
        kicker = f"Recipe · {cat}"
    spec = {"path": path, "slug": og_auto_slug(path), "kicker": kicker, "title": t, "accent": accent}
    if path == "ignite/index.html":
        spec.update(theme="ignite", variant="hub", kicker="Ignite 2026", accent="#c40068",
                    title="Short, source-linked news for tenant admins")
    elif _ignite_news(path):
        spec.update(theme="ignite", variant="news", kicker="News · Ignite 2026", accent="#c40068")
    spec["hash"] = og_auto_hash(spec)
    OG_AUTO[path] = spec
    alt_auto = (f"{C.SITE_NAME} Ignite 2026: {spec['title']}" if spec.get("theme") == "ignite"
                else f"{C.SITE_NAME} {kicker.split(' · ')[0].lower()}: {t}")
    if _og_manifest().get(spec["slug"]) == spec["hash"] and (_OG_DIR / f'{spec["slug"]}.jpg').exists():
        return f'og/p/{spec["slug"]}.jpg', alt_auto
    return f, alt   # card missing or stale (e.g. CI without Chrome): fall back to the generic image


def write_og_pages(root):
    d = _pl.Path(root) / ".cache"
    d.mkdir(exist_ok=True)
    (d / "og-pages.json").write_text(_json.dumps(sorted(OG_AUTO.values(), key=lambda s: s["path"]), indent=1))


# ---------------------------------------------------------------- share buttons (plain links, no third-party scripts)
_SI = {
    "linkedin": ('fill', '<path d="M4 9h3.2v11H4zM5.6 3.6a1.85 1.85 0 110 3.7 1.85 1.85 0 010-3.7zM9.8 9h3v1.5c.5-.9 1.6-1.8 3.3-1.8 3.4 0 4 2.2 4 5.1V20h-3.2v-5.5c0-1.3 0-3-1.8-3s-2.1 1.4-2.1 2.9V20H9.8z"/>'),
    "x": ('fill', '<path d="M17.8 3h3.1l-6.8 7.8L22 21h-6.2l-4.9-6.4L5.3 21H2.2l7.3-8.3L2 3h6.4l4.4 5.8zm-1.1 16.2h1.7L7.4 4.7H5.6z"/>'),
    "reddit": ('fill', '<path fill-rule="evenodd" d="M12 8.2c-4.6 0-8.3 2.6-8.3 5.9S7.4 20 12 20s8.3-2.6 8.3-5.9S16.6 8.2 12 8.2zM8.8 15.4a1.4 1.4 0 110-2.8 1.4 1.4 0 010 2.8zm6.4 0a1.4 1.4 0 110-2.8 1.4 1.4 0 010 2.8z"/><circle cx="17.6" cy="4.6" r="1.6"/><path d="M12.6 8.3l1.3-4.4 3.7.8-.2.9-2.8-.6-1 3.4z"/>'),
    "bluesky": ('fill', '<path d="M6.3 4.4C8.6 6.1 11 9.6 12 11.4c1-1.8 3.4-5.3 5.7-7 1.6-1.2 4.3-2.2 4.3.9 0 .6-.4 5.2-.6 5.9-.7 2.6-3.3 3.2-5.6 2.8 4 .7 5 2.9 2.8 5.2-4.2 4.3-6-1.1-6.5-2.5L12 16l-.1.7c-.5 1.4-2.3 6.8-6.5 2.5-2.2-2.3-1.2-4.5 2.8-5.2-2.3.4-4.9-.2-5.6-2.8C2.4 10.5 2 5.9 2 5.3c0-3.1 2.7-2.1 4.3-.9z"/>'),
    "mail": ('stroke', '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3.5 6.5l8.5 6.5 8.5-6.5"/>'),
    "link": ('stroke', T._P["link"]),
    "share": ('stroke', '<circle cx="18" cy="5.5" r="2.5"/><circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="18.5" r="2.5"/><path d="M8.2 10.8l7.6-4.1M8.2 13.2l7.6 4.1"/>'),
}


def _sic(name):
    kind, body = _SI[name]
    attrs = 'fill="currentColor" stroke="none"' if kind == "fill" else 'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'
    return f'<svg class="shr-i" width="1em" height="1em" viewBox="0 0 24 24" aria-hidden="true" focusable="false" {attrs}>{body}</svg>'


def share_bar(path, title, where="top", tags=None):
    """Share links. tags = 3-4 hashtags without '#' (build_hashtags.for_path): added to X (hashtags= param),
    Bluesky and email text, the mobile X app / native share text, and shown as a small row in the end-of-page bar.
    LinkedIn's share-offsite URL only accepts the page URL, so LinkedIn picks up title/description from the OG tags."""
    from urllib.parse import quote
    import build_hashtags as HT
    tags = tuple(HT.for_path(path) if tags is None else tags)
    hs = " ".join("#" + x for x in tags)
    url = f"{SITE}/{path}"
    u, t = quote(url, safe=""), quote(title, safe="")
    xh = f"&hashtags={quote(','.join(tags), safe=',')}" if tags else ""
    links = [
        ("linkedin", "LinkedIn", f"https://www.linkedin.com/sharing/share-offsite/?url={u}"),
        ("x", "X", f"https://x.com/intent/post?text={t}&url={u}{xh}"),
        ("reddit", "Reddit", f"https://www.reddit.com/submit?url={u}&title={t}"),
        ("bluesky", "Bluesky", f"https://bsky.app/intent/compose?text={quote(title + ' ' + url + (chr(10) + hs if hs else ''), safe='')}"),
        ("mail", "Email", f"mailto:?subject={t}&body={quote(title + chr(10) + chr(10) + url + (chr(10) + chr(10) + hs if hs else ''), safe='')}"),
    ]
    dt = f' data-tags="{esc(hs)}"' if hs else ""
    a = "".join(f'<a class="shr-b shr-{k}" href="{E(h, quote=True)}"'
                + (f' data-x-app data-title="{esc(title)}" data-url="{E(url, quote=True)}"{dt}' if k == "x" else "")
                + ('' if k == "mail" else ' target="_blank" rel="noopener noreferrer"')
                + f' aria-label="Share on {n}' + (' (opens in a new tab)' if k != "mail" else '') + f'" title="Share on {n}">{_sic(k)}<span>{n}</span></a>'
                for k, n, h in links)
    a = a.replace('aria-label="Share on Email"', 'aria-label="Share by email"').replace('title="Share on Email"', 'title="Share by email"')
    a += (f'<button class="shr-b" type="button" data-share-copy="{E(url, quote=True)}" aria-label="Copy link to this page">{_sic("link")}<span>Copy link</span></button>'
          f'<button class="shr-b shr-native" type="button" data-share-native data-title="{esc(title)}" data-url="{E(url, quote=True)}"{dt} aria-label="Share with an app on this device" hidden>{_sic("share")}<span>Share…</span></button>')
    if hs and where != "top":
        a += f'<span class="shr-h" aria-label="Suggested hashtags">{esc(hs)}</span>'
    lab = "Share this page" if where == "top" else "Found this useful? Share it with a colleague"
    return f'<div class="shr shr-{where}" role="group" aria-label="{"Share this page" if where == "top" else "Share this page (end of page)"}"><span class="shr-l">{lab}</span>{a}</div>'


_SHARE_RULES = [  # (path regex, top-insert regex (insert AFTER match), bottom-insert regex (insert BEFORE match))
    (r"^recipes/(?!index)[^/]+\.html$", r'id="rx-steps">.*?</script></div>', r'<section class="vs" id="verified"'),
    (r"^guides/copilot-license-checks\.html$", r'data-print="1">.*?</button></div>', r'<section class="vs" id="verified"'),
    (r"^guides/(?!index)[^/]+\.html$", r'<div class="gd-body">', r'<section class="vs" id="verified"'),
    (r"^security/[a-z0-9-]+-[a-z0-9-]+\.html$", r'<article class="doc">', r'<section class="vs" id="verified"'),
    (r"^(code/(?!index)[^/]+|tools/(mail-dns-checker|json-formatter|jwt-decoder|powershell-builder|config-generator|security-checker|graph-permissions|azure-naming|json-diff|license-calculator))\.html$", r'<article class="doc[^"]*"><p class="pd">.*?</p>', r'</article>'),
    (r"^newsletter-sample\.html$", r'<article class="doc nl">', r'</article></main>'),
    # news, security tools and policy templates: same layout as the security pages (verification card first, sources last)
    (r"^(news|tools|policies)/(?!index)[^/]+\.html$", r'<article class="doc">', r'<section class="vs" id="verified"'),
    (r"^ai/index\.html$", r'<article class="prose doc ai-hub">', r'</article></main>'),
    (r"^ignite/index\.html$", r'<article class="prose doc ignite-hub">', r'</article></main>'),
    (r"^ai/readiness-check/index\.html$", r'<p class="fine air-dates">.*?</p>', r'<script src="[^"]*ai-readiness\.js'),
]


def add_share(html, path, title):
    for pr, top, bot in _SHARE_RULES:
        if re.match(pr, path):
            m = re.search(top, html, re.S)
            b = re.search(bot, html)
            if not m or not b:
                raise SystemExit(f"share bar: marker not found on {path}")
            return html[:m.end()] + share_bar(path, title, "top") + html[m.end():b.start()] + share_bar(path, title, "end") + html[b.start():]
    return html


# ---------------------------------------------------------------- homepage featured carousel (data-driven, rotates with new content)
def featured(R, CY, guides, Q):
    """5 slides: pinned Copilot guide, latest exploited vulnerability, newest recipe, quick guide, Windows 11 guide.
    'Latest' is computed from data, so the nightly routine's new entries rotate in automatically."""
    G1, G2 = guides[0], guides[1]
    ns = lambda g: sum(len(p["steps"]) for p in g.PHASES)
    vkey = lambda e: e.get("kev_added") or e.get("advisory_date") or e.get("updated") or ""
    vulns = [e for e in CY if e["type"] == "vulnerability"]
    ms = [e for e in vulns if "Microsoft" in (e.get("vendor") or "")]  # homepage = Microsoft track; other vendors live in the second track
    v = max([e for e in ms if e.get("exploited")] or ms, key=vkey) if ms else None
    r = max(R, key=lambda x: (x.get("created", ""), x.get("updated", ""), x["id"]))
    first = lambda s: (s.split(". ")[0].rstrip(".") + ".") if s else ""
    slides = [dict(k="Pillar guide", t=G1.TITLE, s=f"{len(G1.PHASES)} phases and {ns(G1)} steps, from licensing and admin roles to the oversharing clean-up, labels, DLP and pilot.",
                   d=G1.VERIFIED, dl="Verified", u=f"guides/{G1.SLUG}.html", cta="Read the guide", img="og/guide-secure-copilot-rollout.png", c="c1")]
    if v:
        lab = "Vulnerability watch · " + ("Exploited · " if v.get("exploited") else "") + v.get("severity", "")
        slides.append(dict(k=lab, t=v["title"], s=first(v["summary"]), d=vkey(v), dl="Advisory" if not v.get("kev_added") else "Added to CISA KEV",
                           u=f'security/{v["id"]}.html', cta="What to patch", img="og/security.png", c="c3"))
    slides.append(dict(k=f'New recipe · {r["category"]}', t=r["title"], s=first(r["problem"]), d=r.get("created") or r.get("updated"), dl="Published",
                       u=f'recipes/{r["id"]}.html', cta="Open the recipe", img=f'og/cat-{OG_CATS.get(r["category"], "copilot")}.png', c="c2"))
    slides.append(dict(k="Quick guide · 1 page + PDF", t=Q.TITLE, s="Base licenses, mailboxes, update channel, network and oversharing: a pre-flight check you can run in an afternoon.",
                       d=Q.VERIFIED, dl="Verified", u=f"guides/{Q.SLUG}.html", cta="Run the checks", img="og/quick-copilot-license-checks.png", c="c4"))
    slides.append(dict(k="Pillar guide", t=G2.TITLE, s=f"{len(G2.PHASES)} phases: CIS Level 1 vs Level 2, Intune vs GPO, Credential Guard, ASR, BitLocker and compliance scans.",
                       d=G2.VERIFIED, dl="Verified", u=f"guides/{G2.SLUG}.html", cta="Read the guide", img="og/guide-windows-11-cis-hardening.png", c="c5"))
    return slides


def _webp(img):
    """WebP copies (1200w + 640w) of a carousel image, committed next to the PNG in assets/og/.
    Regenerated when the PNG is newer and Pillow is installed; without them the <picture> keeps only the PNG."""
    import pathlib
    png = pathlib.Path(__file__).resolve().parent / "assets" / img
    big, small = png.with_suffix(".webp"), png.with_name(png.stem + "-640.webp")
    try:
        from PIL import Image
        if png.exists() and (not big.exists() or big.stat().st_mtime < png.stat().st_mtime):
            with Image.open(png) as im:
                im = im.convert("RGB")
                im.save(big, "WEBP", quality=82, method=6)
                im.resize((640, round(640 * im.height / im.width)), Image.LANCZOS).save(small, "WEBP", quality=80, method=6)
    except ImportError:
        pass
    return big.exists() and small.exists()


def carousel(rel, slides, n_recipes, last_verified, top="", lead="", band=False):
    n = len(slides)
    items, dots = "", ""
    for i, s in enumerate(slides):
        load = 'fetchpriority="high"' if i == 0 else 'loading="lazy"'
        items += (f'<div class="car-s car-{s["c"]}" role="group" aria-roledescription="slide" aria-label="{i + 1} of {n}: {esc(s["t"])}" id="car-s{i}">'
                  f'<div class="car-tx"><p class="car-k">{esc(s["k"])}</p><h2 class="car-t"><a href="{rel}{s["u"]}">{esc(s["t"])}</a></h2>'
                  f'<p class="car-sum">{esc(s["s"])}</p><p class="car-m">{T.icon("clock")}{esc(s["dl"])} <time datetime="{s["d"]}">{T.fmt(s["d"])}</time></p>'
                  f'<a class="btn hx-p car-cta" href="{rel}{s["u"]}" tabindex="-1" aria-hidden="true">{esc(s["cta"])} →</a></div>'
                  f'<a class="car-img" href="{rel}{s["u"]}" tabindex="-1" aria-hidden="true"><picture>'
                  # the image is hidden below 860px (CSS), so phones get a 1x1 placeholder instead of a 1200px PNG
                  f'<source media="(max-width: 860px)" srcset="data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==">'
                  + (f'<source type="image/webp" srcset="{rel}assets/{s["img"][:-4]}-640.webp 640w, {rel}assets/{s["img"][:-4]}.webp 1200w" sizes="(max-width: 1200px) 45vw, 540px">' if _webp(s["img"]) else "") +
                  f'<img src="{rel}assets/{s["img"]}" alt="" width="1200" height="630" decoding="async" {load}></picture></a></div>')
        dots += f'<button type="button" class="car-dot" aria-controls="car-s{i}" aria-label="Show slide {i + 1}: {esc(s["t"])}"{" aria-current=true" if i == 0 else ""}></button>'
    arrow = lambda d: f'<svg viewBox="0 0 24 24" width="1em" height="1em" aria-hidden="true"><path d="{"M15 5l-7 7 7 7" if d < 0 else "M9 5l7 7-7 7"}"/></svg>'
    box = (f'<div class="car-box" aria-roledescription="carousel" aria-label="Featured articles" role="region">'
           f'<div class="car-vp" id="car-vp" aria-live="off" tabindex="-1">{items}</div>'
           f'<div class="car-ctl"><button type="button" class="car-nav car-prev" aria-label="Previous slide" aria-controls="car-vp">{arrow(-1)}</button>'
           f'<div class="car-dots" role="group" aria-label="Choose slide">{dots}</div>'
           f'<button type="button" class="car-nav car-next" aria-label="Next slide" aria-controls="car-vp">{arrow(1)}</button>'
           f'<button type="button" class="car-play" aria-label="Pause automatic slide show" hidden>'
           f'<svg class="car-pi" viewBox="0 0 24 24" width="1em" height="1em" aria-hidden="true"><path class="pp-pause" d="M8 5v14M16 5v14"/><path class="pp-play" d="M8 5l11 7-11 7z"/></svg></button></div></div>')
    if band:
        return (f'<section class="feat wrap" aria-labelledby="feat-h"><div class="nw-sh-row"><h2 id="feat-h">Featured</h2></div>'
                f'{top}{box}</section>')
    return (f'<section class="hx car" aria-labelledby="hx-title"><div class="hx-bg" aria-hidden="true"><i class="o1"></i><i class="o2"></i><i class="o3"></i></div>'
            f'<div class="wrap"><h1 id="hx-title" class="car-h1">Independent Microsoft Cloud &amp; Modern Workplace playbooks</h1><p class="car-sub">Identity, devices, Copilot and automation for people who run tenants: exact settings, scripts, rollback and a source for every claim. <a href="#tasks">Explore by task ↓</a> · <a href="#infra">Cybersecurity &amp; Infrastructure track</a></p>{lead}'
            f'<p class="hx-badge car-badge"><span class="dot" aria-hidden="true"></span>{n_recipes} recipes, every one checked against its sources · last verified {T.fmt(last_verified)}</p>{top}'
            f'{box}</div></section>')


# ---------------------------------------------------------------- homepage task hubs (2026-10-31)
def task_hubs(rel, R, guides, quick, CYL, tools, pols):
    """'What are you trying to solve?': four task hubs that deep-link into existing content. Counts computed from data."""
    from urllib.parse import quote_plus as qp
    G1, G2 = guides[0], guides[1]
    G3 = guides[2] if len(guides) > 2 else None
    G4 = guides[3] if len(guides) > 3 else None
    G5 = guides[4] if len(guides) > 4 else None
    GABR = next((g for g in guides if g.SLUG == "admin-by-request-endpoint-privilege"), None)
    GABRP = next((g for g in guides if g.SLUG == "admin-by-request-intune-win32-packaging"), None)
    GPA = next((g for g in guides if g.SLUG == "entra-private-access-vpn-replacement"), None)
    GADCS = next((g for g in guides if g.SLUG == "adcs-hardening-tier0"), None)
    GPTH = next((g for g in guides if g.SLUG == "purple-team-hybrid-identity"), None)
    GEAS = next((g for g in guides if g.SLUG == "external-attack-surface-osint"), None)
    GAIG = next((g for g in guides if g.SLUG == "enterprise-ai-governance"), None)
    tc = dict(tag_counts(R))
    tag = lambda t: f'{rel}?t={qp(t)}#library'
    exploited = sum(1 for e in CYL if e["type"] == "vulnerability" and e.get("exploited"))
    m365_tools = sum(1 for e in tools if e["category"] in ("M365 & Entra", "Cloud assessment"))
    ai_n = sum(1 for r in R if {"Copilot", "Agents", "Licensing", "Prompts"} & set(tags_for(r)))
    sec_n = sum(1 for r in R if {"Conditional Access", "Identity", "Purview & DLP", "Security"} & set(tags_for(r)))
    pid = {p["id"] for p in pols}
    ap_n = sum(1 for r in R if "autopilot" in r["title"].lower())
    L = lambda u, t, n=None: f'<li><a href="{u}">{t}' + (f' <span>{n}</span>' if n else "") + '</a></li>'
    hubs = [
        ("shield", "Secure", "Identity, Conditional Access, Defender, Purview",
         "Close sign-in gaps, stop oversharing and patch what is being exploited.",
         ([L(f'{rel}guides/{G3.SLUG}.html', "Cloud hardening + adversary emulation")] if G3 else [])
         + ([L(f'{rel}guides/{GPA.SLUG}.html', "Replace VPN with Entra Private Access")] if GPA else [])
         + ([L(f'{rel}guides/{GADCS.SLUG}.html', "Harden AD CS as Tier 0")] if GADCS else [])
         + ([L(f'{rel}guides/{GPTH.SLUG}.html', "Purple team: network to hybrid identity")] if GPTH else [])
         + ([L(f'{rel}guides/{GEAS.SLUG}.html', "Map external attack surface (OSINT)")] if GEAS else [])
         + [L(tag("Conditional Access"), "Conditional Access", tc.get("Conditional Access")),
          L(tag("Identity"), "Identity &amp; threat protection", tc.get("Identity")),
          L(tag("Purview & DLP"), "Purview &amp; DLP", tc.get("Purview & DLP")),
          L(f'{rel}recipes/ca-production-lockout-mistakes.html', "CA mistakes that cause lockouts") if any(r["id"] == "ca-production-lockout-mistakes" for r in R) else "",
          L(f'{rel}policies/index.html', "Security policy templates", len(pols))],
         (f'{rel}guides/{G3.SLUG}.html' if G3 else f'{rel}?t=Security#library'),
         ("Open the cloud hardening guide" if G3 else f"All {tc.get('Security', sec_n)} security recipes")),
        ("layers", "Manage", "Intune, Windows, Autopilot, devices",
         "Autopilot provisioning, compliance baselines, hardened Windows 11 and clean joiner/leaver handling.",
         [L(tag("Intune"), "Intune &amp; device recipes", tc.get("Intune"))]
         + ([L(f'{rel}search/index.html?q=Autopilot', "Windows Autopilot", ap_n)] if ap_n else [])
         + ([L(f'{rel}guides/{G5.SLUG}.html', "Onboard servers to Azure Arc")] if G5 else [])
         + ([L(f'{rel}guides/{G4.SLUG}.html', "Server patching with Azure Update Manager")] if G4 else [])
         + ([L(f'{rel}guides/{GABR.SLUG}.html', "Remove local admin rights (Admin By Request)")] if GABR else [])
         + ([L(f'{rel}guides/{GABRP.SLUG}.html', "Package Admin By Request for Intune (Win32)")] if GABRP else [])
         + [L(f'{rel}guides/{G2.SLUG}.html', "Windows 11 CIS hardening guide"),
          L(f'{rel}security/endpoint.html', "Endpoint &amp; client security"),
          L(f'{rel}security/harden-windows-laps.html', "Windows LAPS hardening")]
         + ([L(f'{rel}policies/onboarding-checklist.html', "Joiner / leaver checklists")] if "onboarding-checklist" in pid else []),
         f'{rel}guides/{G2.SLUG}.html', "Open the Windows 11 guide"),
        ("target", "Deploy AI", "Copilot, agents, governance",
         "Govern Copilot and third-party enterprise LLMs before users find the gaps.",
         ([L(f'{rel}guides/{GAIG.SLUG}.html', "Enterprise AI governance (all LLMs)")] if GAIG else [])
         + [L(f'{rel}guides/{G1.SLUG}.html', "Secure Copilot rollout guide"),
          L(f'{rel}guides/{quick.SLUG}.html', "Copilot pre-flight checks"),
          L(tag("Copilot"), "Copilot recipes", tc.get("Copilot")),
          L(tag("Agents"), "Agents &amp; Copilot Studio", tc.get("Agents")),
          L(tag("Licensing"), "Licensing &amp; reporting", tc.get("Licensing"))]
         + ([L(f'{rel}policies/ai-copilot-use-policy.html', "AI use policy template")] if "ai-copilot-use-policy" in pid else []),
         (f'{rel}guides/{GAIG.SLUG}.html' if GAIG else f'{rel}guides/{G1.SLUG}.html'),
         ("Open the AI governance guide" if GAIG else "Start with the rollout guide")),
        ("list", "Automate", "PowerShell, Graph, scripts, tools",
         "Copy-paste PowerShell and Graph, plus assessment and pentest tooling for the tenant and beyond.",
         [L(f'{rel}code/index.html', "Code Library: copy-ready snippets", len(list((__import__("pathlib").Path(__file__).resolve().parent / "data" / "code").glob("*.json"))) or None),
          L(tag("PowerShell & Graph"), "PowerShell &amp; Graph recipes", tc.get("PowerShell & Graph")),
          L(tag("Prompts"), "Admin prompt templates", tc.get("Prompts")),
          L(f'{rel}tools/index.html?f=m365-entra#tools', "M365 &amp; Entra assessment tools", m365_tools or None),
          L(f'{rel}tools/index.html', "All security &amp; pentest tools", len(tools))]
         + ([L(f'{rel}guides/{G3.SLUG}.html', "Project: chain the M365/Entra tools")] if G3 else []),
         f'{rel}tools/index.html', "Open the tools"),
    ]
    cards = "".join(
        f'<div class="tk-c tk-{i}"><p class="sh-k">{T.icon(ic)}{esc(k)}</p><h3>{esc(scope)}</h3><p class="tk-d">{esc(d)}</p>'
        f'<ul class="tk-l">{"".join(li)}</ul><a class="sh-go" href="{go}">{esc(gol)} {T.icon("arrow")}</a></div>'
        for i, (ic, k, scope, d, li, go, gol) in enumerate(hubs, 1))
    return (f'<section class="tk-hub wrap" id="tasks" aria-labelledby="tk-h"><p class="sec-k">Microsoft Cloud &amp; Modern Workplace · explore by task</p>'
            f'<h2 id="tk-h">What are you trying to solve?</h2><div class="tk-g">{cards}</div>'
            + _tier_strip(rel, R, guides, quick) + '</section>')


def _tier_strip(rel, R, guides, quick):
    """Three content levels with live counts, linking to the sections on /guides/."""
    import build_tiers as TR
    n = {"pillar": 0, "technical": 0, "recipe": len(R)}
    for g in list(guides) + [quick]:
        n[TR.guide_tier(g)] += 1
    return ('<p class="tk-tiers"><span class="fine">Three levels:</span>'
            + "".join(f'<a href="{rel}guides/index.html#tier-{t}"><span class="tier tier-{t}">{TR.TIERS[t][1]}</span> {n[t]}</a>'
                      for t in ("pillar", "technical", "recipe")) + '</p>')


# ---------------------------------------------------------------- homepage second track (2026-10-31)
def infra_track(rel, CYL, tools, pols):
    """Compact, clearly secondary band: Cybersecurity & Infrastructure (non-Microsoft CVEs, hardening, tools, templates)."""
    vk = lambda e: e.get("kev_added") or e.get("advisory_date") or ""
    other = sorted((e for e in CYL if e["type"] == "vulnerability" and e.get("exploited") and "Microsoft" not in (e.get("vendor") or "")), key=vk, reverse=True)
    expl = sum(1 for e in CYL if e["type"] == "vulnerability" and e.get("exploited"))
    hard = sum(1 for e in CYL if e["type"] == "hardening")
    L = lambda u, t, n: f'<li><a href="{rel}{u}">{t} <span>{n}</span></a></li>'
    latest = " · ".join(f'<a href="{rel}security/{e["id"]}.html">{esc((e.get("vendor") or "").split(" (")[0])} {esc(e["cves"][0]["id"] if e.get("cves") else "")}</a>' for e in other[:3])
    return (f'<section class="t2 wrap" id="infra" aria-labelledby="t2-h"><div class="t2-in"><div class="t2-tx"><p class="sec-k t2-k">Second track</p>'
            f'<h2 id="t2-h">Cybersecurity &amp; Infrastructure</h2><p>Beyond the tenant: exploited CVEs in network, server and virtualisation products, '
            f'hardening baselines, pentest tooling and policy templates.</p>'
            + (f'<p class="t2-new fine">Latest exploited: {latest}</p>' if latest else "") +
            f'</div><ul class="t2-l">{L("security/index.html#watch", "Vulnerability watch", expl)}{L("security/index.html#hardening", "Hardening recipes", hard)}'
            f'{L("tools/index.html", "Security &amp; pentest tools", len(tools))}{L("policies/index.html", "Policy templates", len(pols))}</ul></div></section>')


# ---------------------------------------------------------------- UX Pack 1: code lang, heading IDs, reading time, skip target, prev/next
_LANG_DISPLAY = {
    "powershell": "PowerShell",
    "ps": "PowerShell",
    "ps1": "PowerShell",
    "pwsh": "PowerShell",
    "kql": "KQL",
    "json": "JSON",
    "yaml": "YAML",
    "yml": "YAML",
    "azurecli": "Azure CLI",
    "azcli": "Azure CLI",
    "az": "Azure CLI",
    "bash": "Bash",
    "sh": "Bash",
    "shell": "Bash",
    "zsh": "Bash",
    "http": "HTTP",
    "xml": "XML",
    "sql": "SQL",
    "cmd": "CMD",
    "bat": "CMD",
    "dns": "DNS",
    "reg": "Registry",
    "bicep": "Bicep",
    "terraform": "Terraform",
    "hcl": "Terraform",
    "python": "Python",
    "py": "Python",
    "javascript": "JavaScript",
    "js": "JavaScript",
    "csharp": "C#",
    "c#": "C#",
    "ini": "INI",
    "txt": "",
    "text": "",
    "plaintext": "",
}


def normalize_code_lang(lang):
    if not lang:
        return ""
    k = lang.strip().lower()
    return _LANG_DISPLAY.get(k, lang.strip())


def detect_code_lang(code, label=""):
    """Conservative language detection for <pre class="cb"> blocks. Returns '' rather than guessing on plain text."""
    import html as _html
    txt = _html.unescape(code or "").strip()
    if not txt:
        return ""
    lab = _html.unescape(label or "").strip().lower()
    if lab:
        for pat, disp in (
            (r"\bkql\b|kusto|hunting query", "KQL"),
            (r"\bpowershell\b|\bgraph sdk\b|\bexchange online\b|\bmggraph\b|\bps1\b", "PowerShell"),
            (r"\bazure cli\b|\baz cli\b", "Azure CLI"),
            (r"\bjson\b", "JSON"),
            (r"\byaml\b|\byml\b", "YAML"),
            (r"\bhttp\b|\brest\b|\bgraph request\b", "HTTP"),
            (r"\bbash\b|\bshell\b|\blinux\b|\bmacos\b|\bterminal\b|\bcurl\b|\bopenssl\b", "Bash"),
            (r"\bdns\b|\bspf\b|\bdkim\b|\bdmarc\b|\bmta-sts\b|\bcaa\b", "DNS"),
            (r"\bxml\b", "XML"),
            (r"\bsql\b", "SQL"),
            (r"\bcmd\b|\bcommand prompt\b|\bbatch\b", "CMD"),
            (r"\bregistry\b|\.reg\b", "Registry"),
            (r"\bbicep\b", "Bicep"),
            (r"\bterraform\b", "Terraform"),
        ):
            if re.search(pat, lab):
                return disp

    # 1. JSON
    if (txt.startswith("{") and txt.endswith("}")) or (txt.startswith("[") and txt.endswith("]")):
        try:
            json.loads(txt)
            return "JSON"
        except Exception:
            if re.search(r'"[A-Za-z0-9_@.-]+"\s*:', txt):
                return "JSON"

    # 2. HTTP request
    if re.match(r"^(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+(https?://|/\S+)", txt):
        return "HTTP"

    # 3. KQL
    if re.search(r"\|\s*(where|project|summarize|extend|join|order by|sort by|take|top|distinct|mv-expand|parse|render)\b", txt) and (
        re.search(r"\b(SigninLogs|AuditLogs|DeviceEvents|DeviceProcessEvents|DeviceNetworkEvents|EmailEvents|EmailAttachmentInfo|SecurityAlert|SecurityIncident|CloudAppEvents|IdentityLogonEvents|AADNonInteractiveUserSignInLogs|OfficeActivity|AlertEvidence|UrlClickEvents)\b", txt)
        or re.search(r"\bago\(\d+[dhms]\)|\bhas_any\b|\bcontains\b|\bstartswith\b", txt)
    ):
        return "KQL"

    # 4. PowerShell
    if re.search(r"\b(Connect-MgGraph|Connect-ExchangeOnline|Connect-AzAccount|Connect-IPPSSession|Connect-MicrosoftTeams|Connect-SPOService|Connect-PnPOnline|Invoke-MgGraphRequest|Invoke-RestMethod|Search-UnifiedAuditLog|Get-|Set-|New-|Remove-|Update-|Enable-|Disable-|Test-|Import-Module|Install-Module|Add-|Start-|Stop-|Export-|Register-|Grant-|Revoke-|Write-Output|Write-Host|Select-Object|Where-Object|ForEach-Object|Format-Table|ConvertTo-Json|ConvertFrom-Json|Resolve-DnsName|Get-AD[A-Z]|Set-AD[A-Z]|Get-Cs[A-Z]|Get-Exo[A-Z]|Get-Mg[A-Z]|New-Mg[A-Z]|Update-Mg[A-Z]|Remove-Mg[A-Z]|Get-AzureAD|Set-OrganizationConfig|Set-TransportConfig|Set-Mailbox|Set-AdminAuditLogConfig|Get-AdminAuditLogConfig|Set-SPOTenant|Get-SPOTenant|Set-DkimSigningConfig|New-DkimSigningConfig)[A-Za-z0-9]*\b", txt):
        return "PowerShell"
    if re.search(r"\$[A-Za-z_][A-Za-z0-9_]*\s*=", txt) and re.search(r"-(eq|ne|gt|lt|like|match|in|notmatch|and|or)\b|\|\s*(Where|Select|ForEach|Sort|Group|Measure)", txt):
        return "PowerShell"

    # 5. Azure CLI
    if re.search(r"(^|[\n;&|]\s*)az\s+(login|account|ad|group|vm|storage|keyvault|network|monitor|role|policy|connectedmachine|arcdata|extension|rest|resource|aks|webapp|functionapp|config|feature|provider)\b", txt):
        return "Azure CLI"

    # 6. XML
    if txt.startswith("<?xml") or (txt.startswith("<") and txt.endswith(">") and re.search(r"</[A-Za-z][A-Za-z0-9:_-]*>$", txt)):
        return "XML"

    # 7. DNS records
    if re.search(r"\bIN\s+(TXT|MX|CNAME|A|AAAA|CAA|NS|SRV|TLSA)\b", txt) or re.match(r"^(v=spf1|v=DMARC1|v=DKIM1|v=STSv1|v=TLSRPTv1)\b", txt):
        return "DNS"

    # 8. Registry
    if re.search(r"\b(HKLM|HKEY_LOCAL_MACHINE|HKCU|HKEY_CURRENT_USER)\\", txt) or re.match(r"^Windows Registry Editor Version", txt):
        return "Registry"

    # 9. CMD / Windows CLI
    if re.search(r"(^|[\n]\s*)(netsh|certutil|dcdiag|repadmin|nltest|icacls|gpupdate|gpresult|dsregcmd|w32tm|dism|sc\.exe|reg\s+(add|query|delete)|wevtutil|auditpol|vssadmin|bcdedit|net\s+(user|group|localgroup))\b", txt, re.I):
        return "CMD"

    # 10. Bash / Shell
    if txt.startswith("#!/bin/") or re.search(r"(^|[\n;&|]\s*)(sudo|apt|apt-get|dnf|yum|systemctl|journalctl|curl\s+-|wget\s+-|openssl\s+|dig\s+|nmap\s+|ssh\s+|scp\s+|chmod\s+|chown\s+|docker\s+|kubectl\s+|git\s+|brew\s+|defaults\s+(read|write)|profiles\s+|fdesetup\s+|spctl\s+)\S*", txt):
        return "Bash"

    # 11. YAML (multi-line key: value without leading braces)
    lines_y = [ln for ln in txt.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    if len(lines_y) >= 3 and not txt.startswith(("{", "[")) and sum(1 for ln in lines_y if re.match(r"^\s*-?\s*[A-Za-z0-9_.-]+:\s*", ln)) >= len(lines_y) * 0.7:
        return "YAML"

    return ""


def prev_next_nav(prev_item, next_item, label="Adjacent pages"):
    """Previous / Next navigation placed cleanly at the bottom of an article.
    Each item is (title, href, meta_label) or None."""
    if not prev_item and not next_item:
        return ""
    parts = []
    if prev_item:
        t, href, meta = prev_item
        parts.append(
            f'<a class="pn-link pn-prev" href="{href}">'
            f'<span class="pn-dir">← Previous{(" · " + esc(meta)) if meta else ""}</span>'
            f'<span class="pn-t">{esc(t)}</span></a>'
        )
    else:
        parts.append('<span class="pn-empty" aria-hidden="true"></span>')
    if next_item:
        t, href, meta = next_item
        parts.append(
            f'<a class="pn-link pn-next" href="{href}">'
            f'<span class="pn-dir">{(esc(meta) + " · ") if meta else ""}Next →</span>'
            f'<span class="pn-t">{esc(t)}</span></a>'
        )
    else:
        parts.append('<span class="pn-empty" aria-hidden="true"></span>')
    return f'<nav class="pn-nav" aria-label="{esc(label)}">{"".join(parts)}</nav>'


_PRE_CB_RE = re.compile(
    r'(?:(<h4[^>]*>(.*?)</h4>)\s*)?<pre(\s+[^>]*class="[^"]*\bcb\b[^"]*"[^>]*)>(<code[^>]*>)(.*?)(</code>)</pre>',
    re.S | re.I,
)
_HEADING_RE = re.compile(r'<(h[23])(\s[^>]*)?>(.*?)</\1>', re.S | re.I)


def _slugify(text):
    import html as _html
    t = _html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    t = re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")
    return (t[:60].rstrip("-")) or "section"


def _add_heading_ids(html_str):
    """Ensure every h2 and h3 inside article.doc or .gd-body has a unique id without altering existing ids."""
    used = set(re.findall(r'\bid="([^"]+)"', html_str))

    def ensure_ids(segment):
        def repl(m):
            tag, attrs, inner = m.group(1), m.group(2) or "", m.group(3)
            if re.search(r'\bid\s*=', attrs, re.I):
                return m.group(0)
            if re.search(r'class="[^"]*\bsr\b', attrs, re.I):
                return m.group(0)
            base = _slugify(inner)
            cand = base
            n = 2
            while cand in used:
                cand = f"{base}-{n}"
                n += 1
            used.add(cand)
            return f'<{tag}{attrs} id="{cand}">{inner}</{tag}>'
        return _HEADING_RE.sub(repl, segment)

    # Target <article ...>...</article>
    m_art = re.search(r'(<article\b[^>]*>)(.*?)(</article>)', html_str, re.S)
    if m_art:
        return html_str[:m_art.start(2)] + ensure_ids(m_art.group(2)) + html_str[m_art.end(2):]
    # Target guides (<div class="gd-body">...</div></div>)
    m_gd = re.search(r'(<div class="gd-body">)(.*?)(<section class="news"|<footer\b)', html_str, re.S)
    if m_gd:
        return html_str[:m_gd.start(2)] + ensure_ids(m_gd.group(2)) + html_str[m_gd.end(2):]
    return html_str


def _estimate_reading_minutes(html_str):
    """Estimate reading time (~200 wpm, min 1) from main article content."""
    m_art = re.search(r'<article\b[^>]*>(.*?)</article>', html_str, re.S)
    if m_art:
        body = m_art.group(1)
    else:
        m_gd = re.search(r'<div class="gd-body">(.*?)(?:<section class="news"|<footer\b)', html_str, re.S)
        body = m_gd.group(1) if m_gd else html_str
    # Drop scripts, styles, verification footer & prev/next nav from word count
    body = re.sub(r'<(script|style)\b[^>]*>.*?</\1>', ' ', body, flags=re.S | re.I)
    body = re.sub(r'<section class="(?:art-end|vs|nx)"[^>]*>.*?</section>', ' ', body, flags=re.S | re.I)
    body = re.sub(r'<nav class="pn-nav"[^>]*>.*?</nav>', ' ', body, flags=re.S | re.I)
    text = re.sub(r'<[^>]+>', ' ', body)
    words = len(re.findall(r'\b\w+\b', text))
    return max(1, round(words / 200))


def enhance_page_html(html_str, path, og_type="website"):
    """Post-process built HTML for UX Pack 1:
    - Ensure #main-content target exists for the Skip to main content link
    - Add data-lang-label to <pre class="cb"> code blocks
    - For article pages: set data-article="1" on <body>, ensure unique h2/h3 ids, and inject reading time if missing.
    """
    # 1. Skip-link target #main-content
    if 'id="main-content"' not in html_str:
        m_main = re.search(r'<main\b([^>]*)>', html_str)
        if m_main:
            attrs = m_main.group(1)
            if re.search(r'\bid\s*=', attrs):
                html_str = html_str[:m_main.end()] + '<span id="main-content" class="sr" tabindex="-1"></span>' + html_str[m_main.end():]
            else:
                html_str = html_str[:m_main.start()] + f'<main id="main-content"{attrs}>' + html_str[m_main.end():]
        elif '<div class="wrap gd-grid">' in html_str:
            html_str = html_str.replace('<div class="wrap gd-grid">', '<div class="wrap gd-grid" id="main-content">', 1)
        elif '<main class="wrap gd-grid">' in html_str:
            html_str = html_str.replace('<main class="wrap gd-grid">', '<main class="wrap gd-grid" id="main-content">', 1)
        else:
            m_hdr = re.search(r'</header>', html_str)
            if m_hdr:
                html_str = html_str[:m_hdr.end()] + '<span id="main-content" class="sr" tabindex="-1"></span>' + html_str[m_hdr.end():]

    # 2. Code block language labels (preserve existing data-lang for code library filters)
    def _cb_repl(m):
        h4_full, h4_inner, pre_attrs, code_open, code_body, code_close = m.groups()
        if 'data-lang-label=' in pre_attrs:
            return m.group(0)
        m_dl = re.search(r'data-lang="([^"]+)"', pre_attrs)
        if m_dl:
            disp = normalize_code_lang(m_dl.group(1))
        else:
            disp = detect_code_lang(code_body, h4_inner or "")
        if not disp:
            return m.group(0)
        prefix = (h4_full if h4_full else "")
        between = m.group(0)[len(h4_full):m.group(0).index("<pre")] if h4_full else ""
        return f'{prefix}{between}<pre{pre_attrs} data-lang-label="{esc(disp)}">{code_open}{code_body}{code_close}</pre>'

    html_str = _PRE_CB_RE.sub(_cb_repl, html_str)

    # 3. Article-only enhancements
    if og_type == "article":
        html_str = html_str.replace("<body>", '<body data-article="1">', 1)
        html_str = _add_heading_ids(html_str)
        # Reading time (only when not already displayed)
        if "min read" not in html_str.lower() and "reading time" not in html_str.lower():
            mins = _estimate_reading_minutes(html_str)
            m_chips = re.search(r'(<ul class="ph-chips">)(.*?)(</ul>)', html_str, re.S)
            if m_chips:
                chip_html = T.chip("clock", f"{mins} min read")
                html_str = html_str[:m_chips.end(2)] + chip_html + html_str[m_chips.end(2):]
            else:
                m_stats = re.search(r'(<dl class="hx-stats">)(.*?)(</dl>)', html_str, re.S)
                if m_stats:
                    stat_html = f'<div><dt>Reading time</dt><dd>{mins} min read</dd></div>'
                    html_str = html_str[:m_stats.end(2)] + stat_html + html_str[m_stats.end(2):]


    # 4. Bookmark / Save button (UX Pack 2) on article, tool and code pages
    _is_bm_page = (
        og_type == "article"
        or (path.startswith(("tools/", "code/")) and path not in ("tools/index.html", "code/index.html")
            and (not path.endswith("/index.html") or path in (
                "tools/security-check/index.html",
                "tools/website-security-check/index.html",
                "tools/m365-self-assessment/index.html",
                "tools/copilot-readiness-check/index.html",
                "tools/ai-tool-risk-triage/index.html",
            )))
        or path == "ai/readiness-check/index.html"
    )
    if _is_bm_page and 'data-bm-btn' not in html_str:
        bm_title, bm_cat, bm_type = _bookmark_meta(html_str, path)
        bm_btn = (
            f'<button type="button" class="bm-btn" data-bm-btn '
            f'data-bm-url="{esc(path)}" data-bm-title="{esc(bm_title)}" '
            f'data-bm-cat="{esc(bm_cat)}" data-bm-type="{esc(bm_type)}" aria-pressed="false">'
            f'{T.icon("bookmark")}<span class="bm-lbl">Save</span></button>'
        )
        m_chips = re.search(r'(<ul class="ph-chips">)(.*?)(</ul>)', html_str, re.S)
        if m_chips:
            html_str = html_str[:m_chips.end(2)] + f'<li class="ph-bm-li">{bm_btn}</li>' + html_str[m_chips.end(2):]
        else:
            m_stats = re.search(r'(<dl class="hx-stats">.*?</dl>)', html_str, re.S)
            if m_stats:
                html_str = html_str[:m_stats.end(1)] + f'<div class="gd-bm-row">{bm_btn}</div>' + html_str[m_stats.end(1):]
            else:
                m_doc = re.search(r'(<article class="doc"[^>]*>)', html_str)
                if m_doc:
                    html_str = html_str[:m_doc.end(1)] + f'<div class="doc-bm-row">{bm_btn}</div>' + html_str[m_doc.end(1):]

    # Page hero sits between <header> and <main>: name it so it is a landmark (WCAG 1.3.1 / axe "region")
    def _hero_region(m):
        tag = m.group(0)
        if 'role=' in tag or 'aria-label' in tag or 'aria-labelledby' in tag:
            return tag
        return tag[:-1] + ' role="region" aria-label="Page introduction">'
    html_str = re.sub(r'<section class="(?:ph|gd-hero|ig-page-hero)(?=[ "])[^"]*"[^>]*>', _hero_region, html_str, count=1)

    return html_str


def _bookmark_meta(html_str, path):
    import html as _html
    m_h1 = re.search(r'<h1[^>]*>(.*?)</h1>', html_str, re.S)
    title = _html.unescape(re.sub(r'<[^>]+>', ' ', m_h1.group(1))) if m_h1 else path
    title = " ".join(title.split())
    if path.startswith("recipes/"):
        typ = "Recipe"
    elif path.startswith("guides/"):
        typ = "Guide"
    elif path.startswith("news/"):
        typ = "News"
    elif path.startswith("security/"):
        typ = "Security"
    elif path.startswith("tools/") or path == "ai/readiness-check/index.html":
        typ = "Tool"
    elif path.startswith("code/"):
        typ = "Code"
    elif path.startswith("policies/"):
        typ = "Policy"
    else:
        typ = "Article"
    cat = typ
    m_k = re.search(r'<p class="ph-k"[^>]*>(.*?)</p>', html_str, re.S)
    if m_k:
        ktxt = " ".join(_html.unescape(re.sub(r'<[^>]+>', ' ', m_k.group(1))).split())
        if "·" in ktxt:
            cat = ktxt.split("·", 1)[1].strip() or typ
        elif ktxt:
            cat = ktxt
    return title, cat, typ


def saved_page_body(rel):
    """Client-side Saved / Bookmarks view (/saved.html). Stored in localStorage (tr:bookmarks); no account needed."""
    crumb = T.crumbs_dark(rel, "saved.html", [("Home", rel + "index.html"), ("Saved", None)])
    hero = T.page_hero(
        rel, crumb, f'{T.icon("bookmark")}Bookmarks · Stored locally',
        "Saved articles",
        "Your bookmarked recipes, guides, news, security advisories and tools. Saved in this browser only — no account or tracking.",
    )
    return (
        hero
        + '<main id="main-content" class="wrap pg"><article class="doc prose bm-page">'
        + f'<div id="bm-app" data-bm-app data-rel="{esc(rel)}">'
        + '<div class="bm-head">'
        + '<p class="bm-summary" data-bm-summary role="status" aria-live="polite">Loading saved articles…</p>'
        + '<div class="bm-head-acts">'
        + '<button type="button" class="bm-clear" data-bm-clear hidden>Clear all</button>'
        + '<span class="bm-confirm" data-bm-confirm hidden>'
        + '<span>Remove all saved items?</span> '
        + '<button type="button" class="bm-yes" data-bm-clear-yes>Yes, clear</button> '
        + '<button type="button" class="bm-no" data-bm-clear-no>Cancel</button>'
        + '</span></div></div>'
        + '<div class="chips bm-filters" data-bm-filters role="group" aria-label="Filter saved items by type" hidden></div>'
        + '<ol class="bm-list" data-bm-list></ol>'
        + '<section class="bm-empty" data-bm-empty hidden>'
        + f'<div class="bm-empty-ic" aria-hidden="true">{T.icon("bookmark")}</div>'
        + '<h2>No saved articles yet</h2>'
        + '<p>Click <strong>Save</strong> at the top of any recipe, guide, news item, security advisory or tool to keep it here for quick access.</p>'
        + '<div class="bm-empty-links">'
        + f'<a class="btn p" href="{rel}index.html#library">Browse recipes</a>'
        + f'<a class="btn" href="{rel}guides/index.html">Guides</a>'
        + f'<a class="btn" href="{rel}news/index.html">News &amp; deadlines</a>'
        + f'<a class="btn" href="{rel}tools/index.html">Tools</a>'
        + '</div></section>'
        + '<noscript><p class="fine">Enable JavaScript to view and manage bookmarks saved in your browser.</p></noscript>'
        + '</div></article></main>'
    )
