"""Copilot & Microsoft 365 oversharing readiness check (/tools/copilot-readiness-check/).

Runs entirely in the browser (assets/copilot-readiness.js): no network requests, no storage.
Questions, weights and links live in data/copilot_readiness.json and are embedded in the page as JSON,
so the visible weighting table and the scoring cannot drift apart.
"""
import json
import pathlib
from html import escape as E
import build_trust as T
import build_report_common as RC

PATH = "tools/copilot-readiness-check/index.html"
PUBLISHED = "2026-12-28"
VERIFIED = "2026-12-28"
TITLE = "Copilot & M365 oversharing readiness check"
LEAD = ("Answer 24 practical questions across SharePoint and Teams oversharing, Purview sensitivity labels and DLP, "
        "Entra ID Conditional Access, and Copilot governance. Get a readiness score per area, a prioritised fix list "
        "with guide and Microsoft Learn links, and a downloadable PDF report. Everything runs in your browser.")
DESC = ("Free, client-side Microsoft 365 Copilot oversharing and readiness check: 24 questions covering SharePoint EEEU "
        "and DAG reports, Purview labels and DLP, Entra Conditional Access, and governance. Nothing leaves your browser.")
DATA = json.loads((pathlib.Path(__file__).parent / "data" / "copilot_readiness.json").read_text(encoding="utf-8"))


def _questions():
    out = []
    n = 0
    for a in DATA["areas"]:
        qs = [q for q in DATA["questions"] if q["area"] == a["id"]]
        out.append(f'<fieldset class="sa-area"><legend>{E(a["title"])}</legend>')
        for q in qs:
            n += 1
            out.append(
                f'<div class="sa-q" id="{q["id"]}-wrap"><p class="sa-qt"><span class="sa-n">{n}.</span> {E(q["q"])}</p>'
                '<div class="sa-opts" role="radiogroup" aria-label="Answer">'
                + "".join(f'<label class="sa-opt"><input type="radio" name="{q["id"]}" value="{v}"> {lab}</label>'
                          for v, lab in (("yes", "Yes"), ("no", "No"), ("unknown", "Not sure")))
                + f'</div><details class="sa-why"><summary>Why it matters and how to check</summary><p>{E(q["why"])}</p>'
                f'<p><strong>Where to look:</strong> {E(q["how"])}</p></details></div>'
            )
        out.append("</fieldset>")
    return "".join(out)


def _weights_table():
    area = {a["id"]: a["title"] for a in DATA["areas"]}
    rows = "".join(f'<tr><td>{E(area[q["area"]])}</td><td>{E(q["q"])}</td><td>{q["w"]}</td></tr>' for q in DATA["questions"])
    return '<table class="sa-w"><thead><tr><th>Area</th><th>Question</th><th>Weight</th></tr></thead><tbody>' + rows + "</tbody></table>"


def body(rel, fmt_date, preview=False):
    data_json = json.dumps(DATA, ensure_ascii=False).replace("<", "\\u003c")
    privacy = (
        '<aside class="co co-info" id="privacy"><p class="co-h">' + T.icon("shield") + "What leaves your browser</p>"
        "<p>Nothing. This check runs 100% locally in your browser: no network requests are made with your answers, "
        "nothing is stored on our servers, and your report is generated locally when you download HTML or save as PDF.</p></aside>"
    )
    form = (
        '<form id="sa-form" class="sa-form" novalidate>' + _questions()
        + '<div class="mdc-bar"><button type="submit" class="btn p">Show my readiness report</button> '
        '<button type="button" class="btn" id="sa-reset">Reset</button> '
        '<span class="fine" id="sa-count" aria-live="polite"></span></div></form>'
        '<div id="sa-out" class="mdc-out" tabindex="-1" aria-live="polite"></div>'
    )
    how = (
        '<section id="how"><h2>How the score works (our weighting)</h2>'
        "<p>" + E(DATA["weighting"]["note"]) + " Each area score is the earned weight divided by the possible weight in that area, times 100. "
        "The overall readiness score is calculated the same way across all 24 controls. Grades: A 90 or more, B 75, C 60, D 40, otherwise F. "
        "Unanswered questions count as Not sure.</p>"
        "<p>The prioritised action list is sorted by weight (3, then 2, then 1), then &quot;No&quot; before &quot;Not sure&quot;, then by area. "
        "For any &quot;Not sure&quot; item, the action starts with exactly where to check the setting in your tenant.</p>"
        "<ul><li>This is a self-assessment based on your answers: nothing is queried against your Microsoft 365 tenant.</li>"
        "<li>Weights reflect Tenant Recipes' judgement of oversharing and rollout risk, not a Microsoft score or compliance certification.</li>"
        "<li>Microsoft 365 licensing, admin portal paths and Purview capabilities evolve frequently; confirm each control in the linked guide and Microsoft Learn page before changing production.</li></ul>"
        '<details class="sa-wt"><summary>Show every control and its weight</summary>' + _weights_table() + "</details>"
        '<p>Related checks: <a href="' + rel + 'tools/m365-self-assessment/">Microsoft 365 security self-assessment</a>, '
        '<a href="' + rel + 'tools/conditional-access-check/">Conditional Access policy check</a>, and the '
        '<a href="' + rel + 'ai/readiness-check/">Enterprise AI readiness check</a>.</p></section>'
    )
    return (
        T.page_hero(
            rel,
            T.crumbs_dark(rel, PATH, [("Home", rel + "index.html"), ("Tools", rel + "tools/index.html"), ("Copilot readiness check", None)]),
            f'{T.icon("shield")}Oversharing &amp; readiness check',
            TITLE,
            E(LEAD),
            T.chip("shield", "100% in your browser") + T.chip("list", "24 Copilot controls") + T.chip("layers", "Download as HTML or PDF"),
            kind="page",
        )
        + '<main class="wrap pg"><article class="doc ap sc-page">'
        + RC.banner(preview)
        + '<p class="fine">Self-assessment based on your answers. Verify high-impact controls directly in your tenant before broad Copilot licensing.</p>'
        + privacy + form + how
        + f'<script type="application/json" id="sa-data">{data_json}</script>'
        + f'<script src="{rel}assets/report-ui.js" defer></script>'
        + f'<script src="{rel}assets/copilot-readiness.js" data-rel="{rel}" defer></script>'
        + '</article></main>'
    )


def build(page, fmt_date, SITE_NAME, preview=False):
    pages = [page(PATH, f"{TITLE}: SharePoint, Purview, Entra & governance | {SITE_NAME}", DESC, lambda rel: body(rel, fmt_date, preview=preview))]
    print(f"Copilot readiness check: {len(pages)} page, {len(DATA['questions'])} questions")
    return pages


def search_docs():
    return [{
        "t": TITLE,
        "k": "Tool",
        "c": "Copilot & Purview",
        "u": PATH,
        "s": DESC,
        "x": "copilot microsoft 365 oversharing readiness check sharepoint eeeu dag restricted content discovery purview sensitivity labels dlp dspm entra conditional access sam pilot governance",
    }]
