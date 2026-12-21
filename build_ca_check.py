"""Conditional Access policy JSON reviewer & baseline gap check (/tools/conditional-access-check/).

Runs 100% in the browser (assets/ca-check.js + assets/report-ui.js): no network requests, no storage.
Checks exported Microsoft Entra Conditional Access policy JSON for emergency access (break-glass) exclusions,
lockout hazards, and coverage against Microsoft's baseline controls.
"""
import json
from html import escape as E
import site_config as C
import build_trust as T
import build_report_common as RC

PATH = "tools/conditional-access-check/index.html"
PUBLISHED = "2026-12-21"
VERIFIED = "2026-12-21"
TITLE = "Conditional Access policy check"
LEAD = ("Paste or upload exported Microsoft Entra Conditional Access policy JSON to check break-glass exclusions, "
        "lockout risks and baseline coverage — including legacy auth, phishing-resistant MFA and device code flow. "
        "Runs entirely in your browser: nothing leaves your device.")
DESC = ("Review Microsoft Entra Conditional Access policy JSON in your browser: break-glass exclusions, "
        "lockout risks, and baseline gap checks. Nothing is sent.")


def _webapp_ld():
    site = C.SITE_URL.rstrip("/")
    if not site:
        return ""
    ld = {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": TITLE,
        "url": f"{site}/tools/conditional-access-check/",
        "applicationCategory": "SecurityApplication",
        "operatingSystem": "Any",
        "browserRequirements": "Requires JavaScript",
        "isAccessibleForFree": True,
        "description": DESC,
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
        "publisher": {"@type": "Organization", "name": C.SITE_NAME, "url": site + "/"},
    }
    return '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("</", r"<\/") + "</script>"


def body(rel, fmt_date, preview=False):
    privacy = (
        '<aside class="co co-info" id="privacy"><p class="co-h">' + T.icon("shield") + "What leaves your browser</p>"
        "<p>Nothing. This page makes zero network requests with your policy JSON and stores nothing in cookies or localStorage. "
        "All parsing and scoring runs locally in JavaScript, and the HTML report downloads directly from your browser.</p></aside>"
    )
    how_export = (
        '<details class="sa-why ca-export"><summary>How to export Conditional Access policies as JSON (3 ways)</summary>'
        "<p><strong>1. Microsoft Graph PowerShell (all policies, fastest):</strong></p>"
        '<pre class="mdc-rec"><code>Connect-MgGraph -Scopes "Policy.Read.All"\n'
        'Get-MgIdentityConditionalAccessPolicy | ConvertTo-Json -Depth 10 | Set-Clipboard</code></pre>'

        '<p><strong>2. Microsoft Graph Explorer:</strong> Run <code>GET https://graph.microsoft.com/v1.0/identity/conditionalAccess/policies</code> and copy the JSON response (the tool accepts the <code>{"value": [...]}</code> wrapper directly).</p>'
        "<p><strong>3. Microsoft Entra admin center:</strong> Go to <strong>Protection &gt; Conditional Access &gt; Policies</strong>, open a policy, and choose <strong>Export</strong> to download a single policy JSON file.</p>"
        "</details>"
    )
    form = (
        '<form id="ca-form" class="sa-form ca-form" novalidate>'
        '<label for="ca-json">Conditional Access policy JSON (single policy, array, or Graph <code>{"value": [...]}</code>)</label>'
        '<textarea id="ca-json" class="ca-ta" rows="10" spellcheck="false" placeholder="Paste Get-MgIdentityConditionalAccessPolicy JSON here, or click &quot;Load sample tenant&quot; below..."></textarea>'
        '<div class="ca-row">'
        '<div class="ca-field"><label for="ca-bg">Known break-glass user or group object IDs (optional, comma-separated)</label>'
        '<input id="ca-bg" type="text" autocomplete="off" spellcheck="false" placeholder="e.g. 11111111-1111-1111-1111-111111111111"></div>'
        '<div class="ca-field ca-file-wrap"><label for="ca-file">Or load a local .json file</label>'
        '<input id="ca-file" type="file" accept=".json,application/json"></div>'
        "</div>"
        '<div class="mdc-bar">'
        '<button type="submit" class="btn p">Check policies</button> '
        '<button type="button" class="btn" id="ca-sample">Load sample tenant (6 policies)</button> '
        '<button type="button" class="btn" id="ca-reset">Reset</button> '
        '<span class="fine" id="ca-status" aria-live="polite"></span>'
        "</div></form>"
        '<div id="ca-out" class="mdc-out" tabindex="-1" aria-live="polite"></div>'
    )
    methodology = (
        '<section id="how"><h2>What this tool checks (and its limits)</h2>'
        "<p>The checker runs 12 static rules grouped into three areas — <strong>Lockout safety &amp; break-glass guardrails</strong> (40 pts), "
        "<strong>Microsoft Entra baseline coverage</strong> (57 pts), and <strong>Device compliance, risk &amp; session hygiene</strong> (18 pts), "
        "normalised to a 0–100 score (A 90+, B 75+, C 60+, D 40+, otherwise F).</p>"
        "<ul>"
        "<li><strong>Break-glass &amp; lockout safety:</strong> checks whether enabled policies targeting <code>All</code> users or privileged directory roles exclude at least one user or group (or your specified emergency access object IDs), and flags unconditional Block-All policies.</li>"
        "<li><strong>Baseline coverage:</strong> checks for enabled policies covering legacy authentication block (<code>exchangeActiveSync</code> + <code>other</code>), MFA for administrators, built-in Phishing-resistant MFA authentication strength (<code>00000000-0000-0000-0000-000000000004</code>), MFA for all users, and blocking <code>deviceCodeFlow</code> via <code>authenticationFlows.transferMethods</code>.</li>"
        "<li><strong>Hardening &amp; hygiene:</strong> checks for managed/compliant device requirements, Entra ID P2 risk-based policies, risky <code>OR</code> operators combining MFA with device compliance, and large exclusion lists.</li>"
        "<li><strong>Static JSON limits:</strong> this tool cannot query your tenant, resolve group memberships, check named location IP ranges, or predict effective sign-in outcomes. Always validate changes in report-only mode and review Entra sign-in logs before enforcing in production.</li>"
        "</ul>"
        "<h3>Official Microsoft Learn references</h3>"
        "<ul>"
        '<li><a href="https://learn.microsoft.com/en-us/entra/identity/conditional-access/concept-conditional-access-policy-common" rel="noopener">Common Conditional Access policies (Microsoft Learn)</a></li>'
        '<li><a href="https://learn.microsoft.com/en-us/entra/identity/role-based-access-control/security-emergency-access" rel="noopener">Manage emergency access accounts in Microsoft Entra ID</a></li>'
        '<li><a href="https://learn.microsoft.com/en-us/entra/identity/authentication/concept-authentication-strengths" rel="noopener">Conditional Access authentication strengths</a></li>'
        '<li><a href="https://learn.microsoft.com/en-us/graph/api/resources/conditionalaccessauthenticationflows?view=graph-rest-1.0" rel="noopener">conditionalAccessAuthenticationFlows resource type (Microsoft Graph v1.0)</a></li>'
        "</ul>"
        '<p>Related Tenant Recipes checks: <a href="' + rel + 'tools/m365-self-assessment/">Microsoft 365 security self-assessment</a>, '
        '<a href="' + rel + 'tools/security-check/">domain &amp; Microsoft 365 DNS check</a>, '
        '<a href="' + rel + 'tools/website-security-check/">website security headers check</a>, and the '
        '<a href="' + rel + 'guides/conditional-access-baseline-report-only-to-enforced.html">Conditional Access baseline guide</a>.</p></section>'
    )
    return (
        T.page_hero(
            rel,
            T.crumbs_dark(rel, PATH, [("Home", rel + "index.html"), ("Tools", rel + "tools/index.html"), ("Conditional Access check", None)]),
            f'{T.icon("shield")}Interactive check',
            TITLE,
            E(LEAD),
            T.chip("shield", "Nothing leaves your browser") + T.chip("list", "12 safety & baseline checks") + T.chip("layers", "Download as HTML or PDF"),
            kind="page",
        )
        + '<main class="wrap pg"><article class="doc ap sc-page">'
        + _webapp_ld()
        + RC.banner(preview)
        + '<p class="fine">Static JSON review for Microsoft Entra Conditional Access policies. Last verified ' + fmt_date(VERIFIED) + ".</p>"
        + privacy + how_export + form + methodology
        + f'<script src="{rel}assets/report-ui.js" defer></script>'
        + f'<script src="{rel}assets/ca-check.js" data-rel="{rel}" defer></script>'
        + "</article></main>"
    )


def build(page, fmt_date, SITE_NAME, preview=False):
    # Keep <title> under 65 chars (48 chars total)
    pages = [page(PATH, f"{TITLE} | {SITE_NAME}", DESC, lambda rel: body(rel, fmt_date, preview=preview))]
    print(f"Conditional Access check: {len(pages)} page")
    return pages


def search_docs():
    return [{
        "t": TITLE, "k": "Tool", "c": "Entra ID", "u": PATH, "s": DESC,
        "x": "conditional access json reviewer checker break glass emergency access lockout legacy auth phishing resistant mfa device code flow entra id baseline"
    }]
