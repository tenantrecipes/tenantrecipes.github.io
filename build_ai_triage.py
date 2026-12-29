"""AI Tool Risk Triage & Approval Template (/tools/ai-tool-risk-triage/). Draft 2026-12-28.

Vendor-neutral, three-step triage for IT and decision-makers: what data goes into an AI tool, how the vendor,
cloud and contract are set up, and how widely and for what the tool will be used. The page returns a
recommendation (Approve / Approve with guardrails / Hold or block), the top risk drivers, concrete guardrails
and a filled-in approval / decision record that can be copied or saved as PDF.
Runs entirely in the browser (assets/ai-tool-risk-triage.js): no network requests, no storage.
"""
from html import escape as E
import build_trust as T
import build_report_common as RC

PATH = "tools/ai-tool-risk-triage/index.html"
PUBLISHED = "2026-12-29"
VERIFIED = "2026-12-29"
TITLE = "AI Tool Risk Triage & Approval Template"
LEAD = ("Should we approve this AI tool? Answer three short steps about the data, the vendor and contract setup, "
        "and how the tool will be used. Get a clear recommendation, the top risk drivers, concrete guardrails and a "
        "filled-in approval and decision record you can copy or save as PDF. Works for any vendor and runs in your browser.")
DESC = ("Free, vendor-neutral AI tool risk triage in your browser: three steps on data, vendor and contract, and usage "
        "give Approve, Approve with guardrails or Hold, plus a filled approval and decision record as PDF.")

# (name, legend, help, [(value, label, hint)])
STEPS = [
    ("data", "Step 1: What data will go into the tool?",
     "Pick the most sensitive kind of data that users will type, paste, upload or connect.",
     [("public", "Public or non-sensitive", "Published material, marketing copy, public documentation."),
      ("internal", "Internal business documents", "Internal notes, plans and drafts that are not public but not confidential."),
      ("personal", "Personal data, HR or other GDPR-regulated data", "Names, contact details, employee, customer or applicant data."),
      ("confidential", "Confidential IP, financials, customer contracts or source code", "Trade secrets, unreleased financials, contracts, proprietary code."),
      ("regulated", "Regulated or critical-infrastructure data", "For example health, payment, government or critical-infrastructure data.")]),
]
VENDOR = [
    ("account", "Account and contract",
     [("enterprise", "Enterprise or paid business plan with a data processing agreement and no training on our data by default"),
      ("paid-unclear", "Paid plan, but the agreement or the training terms are unclear"),
      ("consumer", "Consumer, free or personal account"),
      ("unknown", "Not sure")]),
    ("signin", "Sign-in and audit",
     [("sso-audit", "Single sign-on through Entra ID (or another identity provider) and audit logs available"),
      ("sso", "Single sign-on, but no usable audit logs"),
      ("personal", "Personal or shared login"),
      ("unknown", "Not sure")]),
    ("residency", "Data residency",
     [("approved", "EU/EEA or another region approved by our organisation"),
      ("other", "Another region that is not approved"),
      ("unknown", "Not sure")]),
    ("transparency", "Vendor transparency",
     [("good", "Subprocessors listed, and SOC 2, ISO/IEC 27001 or equivalent assurance available"),
      ("partial", "Some transparency, but gaps remain"),
      ("poor", "Little or no transparency"),
      ("unknown", "Not sure")]),
    ("access", "How data reaches the tool",
     [("standalone", "Standalone: users copy and paste or upload files themselves"),
      ("connectors", "Connected through an API or connectors to Microsoft 365, Google Drive, a CRM or similar"),
      ("unknown", "Not sure")]),
]
USAGE = [
    ("use", "What the tool is used for",
     [("individual", "Individual productivity and drafting"),
      ("team", "Team-wide use, shared prompts, assistants or agents"),
      ("automated", "Automated decisions or customer-facing output")]),
    ("review", "Human review of the output",
     [("yes", "A person reviews the output before it is used or sent"),
      ("no", "No human review before the output is used"),
      ("unknown", "Not sure")]),
    ("scope", "Rollout scope",
     [("pilot", "One person or a small named pilot"),
      ("department", "A department or several teams"),
      ("org", "Organisation-wide")]),
    ("alternative", "Is there an already approved AI tool that covers this need?",
     [("yes", "Yes, an approved alternative exists"),
      ("no", "No approved alternative"),
      ("unknown", "Not sure")]),
]

REFS = [
    ("EU AI Act: regulatory framework for AI (European Commission)", "https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai"),
    ("NIST AI Risk Management Framework", "https://www.nist.gov/itl/ai-risk-management-framework"),
    ("OWASP Top 10 for LLM Applications", "https://genai.owasp.org/"),
    ("Microsoft Purview for AI (Microsoft Learn)", "https://learn.microsoft.com/en-us/purview/ai-microsoft-purview"),
    ("EU data protection rules (European Commission)", "https://commission.europa.eu/law/law-topic/data-protection_en"),
]


def _radios(name, options, legend, hint_idx=False):
    opts = []
    for o in options:
        v, lab = o[0], o[1]
        hint = ('<span class="atr-hint">' + E(o[2]) + "</span>") if hint_idx and len(o) > 2 else ""
        opts.append('<label class="atr-opt"><input type="radio" name="' + name + '" value="' + v + '"> <span>'
                    + E(lab) + hint + "</span></label>")
    return ('<fieldset class="atr-q" id="atr-' + name + '-wrap"><legend>' + E(legend) + "</legend>"
            + "".join(opts) + "</fieldset>")


def _meta():
    fields = [
        ("tool", "Tool name", "text", ' placeholder="e.g. Claude Team, ChatGPT Business, vendor Copilot add-on"'),
        ("requester", "Department / requester", "text", ' placeholder="e.g. Marketing, Jane Doe"'),
        ("date", "Review date", "date", ""),
    ]
    out = ['<fieldset class="atr-meta"><legend>About this review <span class="fine">(optional, only used in your record and PDF)</span></legend><div class="atr-grid">']
    for fid, lab, typ, extra in fields:
        out.append('<div class="atr-field"><label for="atr-' + fid + '">' + lab + '</label>'
                   '<input id="atr-' + fid + '" name="' + fid + '" type="' + typ + '" autocomplete="off"' + extra + "></div>")
    out.append("</div></fieldset>")
    return "".join(out)


def body(rel, fmt_date, preview=False):
    privacy = (
        '<aside class="co co-info" id="privacy"><p class="co-h">' + T.icon("shield") + "What leaves your browser</p>"
        "<p>Nothing. This triage runs 100% locally in your browser: your answers and the tool name are never sent anywhere, "
        "nothing is stored, and the decision record and PDF are created locally. Closing or reloading the page clears everything.</p></aside>"
    )
    s1 = STEPS[0]
    step1 = ('<fieldset class="sa-area atr-step"><legend>' + E(s1[1]) + '</legend><p class="fine">' + E(s1[2]) + "</p>"
             + _radios("data", s1[3], "Most sensitive data that will go into the tool", True).replace('<fieldset class="atr-q"', '<div class="atr-q" role="radiogroup" aria-labelledby="atr-data-lg"').replace("<legend>", '<p class="atr-lg" id="atr-data-lg">').replace("</legend>", "</p>").replace("</fieldset>", "</div>")
             + "</fieldset>")
    step2 = ('<fieldset class="sa-area atr-step"><legend>Step 2: Vendor, cloud &amp; contract setup</legend>'
             + "".join(_radios(n, o, lg) for n, lg, o in VENDOR) + "</fieldset>")
    step3 = ('<fieldset class="sa-area atr-step"><legend>Step 3: Usage scope &amp; risk level</legend>'
             + "".join(_radios(n, o, lg) for n, lg, o in USAGE) + "</fieldset>")
    form = (
        '<form id="sa-form" class="sa-form atr-form" novalidate>' + _meta() + step1 + step2 + step3
        + '<div class="mdc-bar"><button type="submit" class="btn p">Generate triage &amp; approval template</button> '
        '<button type="button" class="btn" id="atr-reset">Reset</button> '
        '<span class="fine" id="atr-count" aria-live="polite"></span></div>'
        '<p class="atr-err" id="atr-err" role="alert" hidden></p></form>'
        '<div id="sa-out" class="mdc-out atr-out" tabindex="-1" aria-live="polite"></div>'
    )
    how = (
        '<section id="how"><h2>How the recommendation works</h2>'
        "<p>The result follows simple, published rules. It is our own triage aid, not a legal assessment or a certification.</p>"
        "<ul>"
        "<li><strong>Hold / Block (High risk)</strong> if any of these apply: regulated or critical-infrastructure data; personal or confidential data in a consumer, free or personal account; "
        "personal or confidential data with a personal or shared login; automated decisions or customer-facing output without confirmed human review; "
        "automated decisions on personal, confidential or regulated data; or connectors to company systems with confidential or regulated data unless there is an enterprise agreement with no training, single sign-on with audit logs and an approved region.</li>"
        "<li><strong>Approve (Low risk)</strong> only if all of these apply: public or internal data; an enterprise agreement with no training by default; single sign-on with audit logs; an approved region; "
        "good vendor transparency (or public data only); individual productivity use; human review (or public data only); a small named pilot; and no connectors to company systems (or public data only).</li>"
        "<li><strong>Approve with guardrails (Medium risk)</strong> in every other case.</li>"
        "<li>If a Hold result involves a need that an already approved tool covers, the record recommends that approved alternative.</li>"
        "<li>Suggested next review: 12 months after the review date for Low, 6 months for Medium, and 3 months for High (reassessment before any use).</li>"
        "</ul>"
        "<p>Related: the <a href=\"" + rel + "ai/readiness-check/\">Enterprise AI readiness check</a>, the guide "
        "<a href=\"" + rel + "guides/enterprise-ai-service-approval.html\">Approve and deploy an AI service, any vendor</a>, "
        "<a href=\"" + rel + "guides/enterprise-ai-governance.html\">Enterprise AI governance</a> and the "
        "<a href=\"" + rel + "policies/ai-copilot-use-policy.html\">AI and Copilot use policy template</a>.</p>"
        "<h3>References</h3><ul>"
        + "".join('<li><a href="' + u + '" rel="noopener">' + E(t) + "</a></li>" for t, u in REFS)
        + "<li>ISO/IEC 42001 (AI management systems) is a useful reference for an organisation-wide AI governance programme.</li>"
        "</ul></section>"
    )
    return (
        T.page_hero(
            rel,
            T.crumbs_dark(rel, PATH, [("Home", rel + "index.html"), ("Tools", rel + "tools/index.html"), ("AI tool risk triage", None)]),
            T.icon("shield") + "AI governance &amp; approval",
            TITLE,
            E(LEAD),
            T.chip("shield", "100% in your browser") + T.chip("list", "3 short steps") + T.chip("layers", "Approval record &amp; PDF"),
            kind="page",
        )
        + '<main class="wrap pg"><article class="doc ap sc-page atr-page">'
        + RC.banner(preview)
        + '<p class="fine">A triage aid based on your answers. Confirm contract terms, data residency and settings with the vendor and your own policies before approving a tool.</p>'
        + privacy + form + how
        + '<script src="' + rel + 'assets/ai-tool-risk-triage.js" defer></script>'
        + "</article></main>"
    )


def build(page, fmt_date, SITE_NAME, preview=False):
    pages = [page(PATH, TITLE + ": approve, guardrails or hold | " + SITE_NAME, DESC,
                  lambda rel: body(rel, fmt_date, preview=preview))]
    print("AI tool risk triage: " + str(len(pages)) + " page")
    return pages


def search_docs():
    return [{
        "t": TITLE,
        "k": "Tool",
        "c": "AI & Copilot",
        "u": PATH,
        "s": DESC,
        "x": "ai tool risk triage approval template decision record shadow ai vendor assessment chatgpt claude gemini copilot dpa no training sso data residency guardrails approve hold block",
    }]
