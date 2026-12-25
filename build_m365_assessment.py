"""Microsoft 365 security self-assessment (/tools/m365-self-assessment/). DRAFT 2026-12-14, not published.

Runs entirely in the browser (assets/m365-assessment.js): no network requests, no storage. Questions, weights and guide links live in
data/self_assessment.json and are embedded in the page as a JSON block, so the visible weighting table and the scoring cannot drift apart.
"""
import json
import pathlib
from html import escape as E
import build_trust as T
import build_report_common as RC

PATH = "tools/m365-self-assessment/index.html"
PUBLISHED = "2026-12-14"
VERIFIED = "2026-12-14"
TITLE = "Microsoft 365 security self-assessment"
LEAD = ("Answer 31 yes/no/not-sure questions about identity, devices, email, data and Copilot, and logging. You get a score per area, a prioritised action list "
        "and a guide link for every action. Everything runs in your browser: nothing you answer is sent anywhere.")
DESC = ("A free Microsoft 365 security self-assessment: 31 questions on identity, devices, email and domains, data and Copilot, and logging. "
        "Score per area, prioritised actions and a guide for each. Runs in your browser; nothing is sent.")
DATA = json.loads((pathlib.Path(__file__).parent / "data" / "self_assessment.json").read_text(encoding="utf-8"))


def _questions(rel):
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
                + f'</div><details class="sa-why"><summary>Why it matters and how to check</summary><p>{E(q["why"])}</p><p><strong>Where to look:</strong> {E(q["how"])}</p></details></div>')
        out.append("</fieldset>")
    return "".join(out)


def _weights_table():
    area = {a["id"]: a["title"] for a in DATA["areas"]}
    rows = "".join(f'<tr><td>{E(area[q["area"]])}</td><td>{E(q["q"])}</td><td>{q["w"]}</td></tr>' for q in DATA["questions"])
    return '<table class="sa-w"><thead><tr><th>Area</th><th>Question</th><th>Weight</th></tr></thead><tbody>' + rows + "</tbody></table>"


def body(rel, fmt_date, preview=False):
    data_json = json.dumps(DATA, ensure_ascii=False).replace("<", "\\u003c")
    privacy = ('<aside class="co co-info" id="privacy"><p class="co-h">' + T.icon("shield") + "What leaves your browser</p>"
               "<p>Nothing. This page makes no network requests with your answers and stores nothing: the answers exist only on this page until you close or reset it. "
               "The report downloads from your own browser.</p></aside>")
    form = (
        '<form id="sa-form" class="sa-form" novalidate>' + _questions(rel)
        + '<div class="mdc-bar"><button type="submit" class="btn p">Show my report</button> <button type="button" class="btn" id="sa-reset">Reset</button> '
        '<span class="fine" id="sa-count" aria-live="polite"></span></div></form>'
        '<div id="sa-out" class="mdc-out" tabindex="-1" aria-live="polite"></div>'
    )
    how = (
        '<section id="how"><h2>How the score works (our weighting)</h2>'
        "<p>" + E(DATA["weighting"]["note"]) + " The area score is the earned weight divided by the possible weight in that area, times 100. "
        "The overall score is calculated the same way across all questions. Grades: A 90 or more, B 75, C 60, D 40, otherwise F. "
        "Unanswered questions count as Not sure.</p>"
        "<p>The action list is sorted by weight (3, then 2, then 1), then &quot;No&quot; before &quot;Not sure&quot;, then by area. For a &quot;Not sure&quot; answer the action starts with where to find out the facts.</p>"
        "<ul><li>This is a self-assessment: it reflects what you believe, not what your tenant is configured to do. Nothing is verified.</li>"
        "<li>The weights are Tenant Recipes' own judgement of impact and effort. They are not a Microsoft score and not a compliance certification, and they ignore your risks, licences and size.</li>"
        "<li>Menu paths and licence requirements change; confirm each action in the linked guide and Microsoft documentation before changing production.</li></ul>"
        '<details class="sa-wt"><summary>Show every question and its weight</summary>' + _weights_table() + "</details>"
        '<p>Related checks: <a href="' + rel + 'tools/conditional-access-check/">Conditional Access policy check</a>, <a href="' + rel + 'tools/security-check/">domain email and Microsoft 365 DNS check</a>, the <a href="' + rel + 'tools/website-security-check/">website security headers check</a>, and the <a href="' + rel + 'ai/readiness-check/">Enterprise AI readiness check</a>.</p></section>'
    )
    return (
        T.page_hero(rel, T.crumbs_dark(rel, PATH, [("Home", rel + "index.html"), ("Tools", rel + "tools/index.html"), ("Microsoft 365 self-assessment", None)]),
                    f'{T.icon("target")}Self-assessment', TITLE, E(LEAD),
                    T.chip("shield", "Nothing is sent") + T.chip("list", "Prioritised actions") + T.chip("layers", "Download as HTML or PDF"), kind="page")
        + '<main class="wrap pg"><article class="doc ap sc-page">'
        + RC.banner(preview) + '<p class="fine">This is a self-assessment based on your own answers. It is not a full security review.</p>'
        + privacy + form + how
        + f'<script type="application/json" id="sa-data">{data_json}</script>'
        + f'<script src="{rel}assets/report-ui.js" defer></script><script src="{rel}assets/m365-assessment.js" data-rel="{rel}" defer></script>'
        + '</article></main>'
    )


def build(page, fmt_date, SITE_NAME, preview=False):
    pages = [page(PATH, f"{TITLE}: identity, devices, email, Copilot and logging | {SITE_NAME}", DESC, lambda rel: body(rel, fmt_date, preview=preview))]
    print(f"Microsoft 365 self-assessment (draft): {len(pages)} page, {len(DATA['questions'])} questions")
    return pages


def search_docs():
    return [{"t": TITLE, "k": "Tool", "c": "Security", "u": PATH, "s": DESC,
             "x": "microsoft 365 security self-assessment questionnaire score identity devices email copilot logging conditional access laps audit"}]
