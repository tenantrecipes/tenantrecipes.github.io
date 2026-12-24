"""UX Pack 3: Code Switcher (Portal / PowerShell / Graph tabs), interactive architecture diagram,
and three fully client-side admin tools under /tools/.

Code Switcher
-------------
Add a recipe to SWITCHERS below (key = recipe id). Each entry has a title, an optional intro and a list of
tabs. A tab is a dict with:
  key    one of "portal", "powershell", "graph" (also used for the remembered preference)
  label  tab text
  lang   language label shown on the code block ("PowerShell", "HTTP", "JSON"); omit for portal steps
  steps  list of portal steps (strings, `backticks` become <code>), or
  code   code text for PowerShell / Graph tabs
  note   optional short note under the panel
Only commands that are already fact-checked in this repository or verified on Microsoft Learn are used.
Guides can use the same component: call code_switcher_html(spec, uid) and place the result in the guide body.

Architecture diagram
--------------------
DIAGRAMS maps a guide slug to a diagram spec. The SVG is generated at build time (no inline styles, so it
passes the strict CSP in tools/security_meta.py). Mermaid is not vendored: it renders labels through HTML
and injects inline style attributes, which the site CSP (style-src 'self' + hashes, no 'unsafe-inline')
would block. assets/diagram.js adds the click-to-explore behaviour.
"""
import json
from html import escape as E

VERIFIED = "2026-12-24"


def esc(s):
    return E(str(s), quote=True)


def _code_inline(s):
    parts = str(s).split("`")
    out = []
    for i, p in enumerate(parts):
        out.append(esc(p) if i % 2 == 0 else "<code>" + esc(p) + "</code>")
    return "".join(out)


# ------------------------------------------------------------------ Code Switcher data
def _code(cid):
    import pathlib
    f = pathlib.Path(__file__).resolve().parent / "data" / "code" / (cid + ".json")
    return json.loads(f.read_text(encoding="utf-8"))["code"]


SWITCHERS = {
    "entra-user-consent-restrict": {
        "title": "Check the user consent setting: portal, PowerShell or Graph",
        "intro": "Three ways to see what the steps above configure. The PowerShell and Graph views read the same authorization policy.",
        "tabs": [
            {"key": "portal", "label": "Portal", "steps": [
                "Entra admin center > Entra ID > Enterprise apps > Consent and permissions > User consent settings.",
                "Read which of the three options is selected, and check Admin consent settings for the admin consent workflow.",
            ]},
            {"key": "powershell", "label": "PowerShell", "lang": "PowerShell", "code": _code("graph-user-consent-setting"),
             "note": "Empty output: users can't consent to apps. A value such as ManagePermissionGrantsForSelf.microsoft-user-default-low means users can consent to low-risk permissions from verified publishers."},
            {"key": "graph", "label": "Graph", "lang": "HTTP",
             "code": "GET https://graph.microsoft.com/v1.0/policies/authorizationPolicy\n\n# Delegated permission: Policy.Read.All\n# The setting is in defaultUserRolePermissions.permissionGrantPoliciesAssigned",
             "note": "Call the endpoint with Graph Explorer or any HTTP client that has a token with Policy.Read.All."},
        ],
        "sources": [
            ("Get authorizationPolicy (Microsoft Graph v1.0)", "https://learn.microsoft.com/en-us/graph/api/authorizationpolicy-get?view=graph-rest-1.0"),
        ],
    },
    "intune-devices-stay-noncompliant": {
        "title": "List non-compliant devices: portal, PowerShell or Graph",
        "intro": "The same query at scale, in the Intune admin center, with Microsoft Graph PowerShell, or as a Microsoft Graph request.",
        "tabs": [
            {"key": "portal", "label": "Portal", "steps": [
                "Intune admin center > Devices > Compliance, then open the compliance policy and review its device status.",
                "Or open Devices > All devices, select a device, and review every compliance policy on it and the Per-setting status.",
                "Reports reflect the last check-in; use Sync on the device before you draw conclusions.",
            ]},
            {"key": "powershell", "label": "PowerShell", "lang": "PowerShell", "code": _code("intune-noncompliant-devices"),
             "note": "Other complianceState values you can filter on: inGracePeriod, conflict, error, unknown."},
            {"key": "graph", "label": "Graph", "lang": "HTTP",
             "code": "GET https://graph.microsoft.com/v1.0/deviceManagement/managedDevices?$filter=complianceState eq 'noncompliant'&$select=deviceName,userPrincipalName,lastSyncDateTime,complianceState\n\n# Delegated permission: DeviceManagementManagedDevices.Read.All"},
        ],
        "sources": [
            ("List managedDevices (Microsoft Graph v1.0)", "https://learn.microsoft.com/en-us/graph/api/intune-devices-manageddevice-list?view=graph-rest-1.0"),
        ],
    },
    "license-inventory-script": {
        "title": "License inventory: portal, PowerShell or Graph",
        "intro": "See purchased and consumed licenses in the admin center, or export per-user assignments with PowerShell or Microsoft Graph.",
        "tabs": [
            {"key": "portal", "label": "Portal", "steps": [
                "Microsoft 365 admin center > Billing > Licenses: each product shows assigned and available licenses.",
                "Open a product to see which users have it assigned.",
            ]},
            {"key": "powershell", "label": "PowerShell", "lang": "PowerShell", "code": _code("graph-license-inventory-csv"),
             "note": "Filter the CSV on AccountEnabled = False to find licenses you can reclaim."},
            {"key": "graph", "label": "Graph", "lang": "HTTP",
             "code": "GET https://graph.microsoft.com/v1.0/subscribedSkus\n\nGET https://graph.microsoft.com/v1.0/users?$select=displayName,userPrincipalName,accountEnabled,assignedLicenses\n\n# subscribedSkus: Organization.Read.All (or Directory.Read.All, LicenseAssignment.Read.All)\n# users: User.Read.All (or Directory.Read.All)"},
        ],
        "sources": [
            ("List subscribedSkus (Microsoft Graph v1.0)", "https://learn.microsoft.com/en-us/graph/api/subscribedsku-list?view=graph-rest-1.0"),
            ("List users (Microsoft Graph v1.0)", "https://learn.microsoft.com/en-us/graph/api/user-list?view=graph-rest-1.0"),
        ],
    },
    "purview-audit-copilot": {
        "title": "Search Copilot audit records: portal or PowerShell",
        "intro": "Find Copilot interactions in the Microsoft Purview audit log from the portal or with Exchange Online PowerShell.",
        "tabs": [
            {"key": "portal", "label": "Portal", "steps": [
                "Purview > Audit > search with activity 'Interacted with Copilot' (record type CopilotInteraction).",
                "Export results; files, sites and other resources Copilot accessed are listed in the AuditData.",
            ]},
            {"key": "powershell", "label": "PowerShell", "lang": "PowerShell", "code": _code("purview-copilot-audit-search"),
             "note": "Unified audit logging must be on (Get-AdminAuditLogConfig shows UnifiedAuditLogIngestionEnabled)."},
        ],
        "sources": [],
    },
}


def code_switcher_html(spec, uid):
    """Render one Code Switcher. uid must be unique on the page (for ids)."""
    tabs, panels = [], []
    for i, t in enumerate(spec["tabs"]):
        tid = "cs-" + uid + "-t-" + t["key"]
        pid = "cs-" + uid + "-p-" + t["key"]
        sel = "true" if i == 0 else "false"
        tb = "0" if i == 0 else "-1"
        tabs.append('<button type="button" class="cs-tab" role="tab" id="' + tid + '" aria-controls="' + pid
                    + '" aria-selected="' + sel + '" tabindex="' + tb + '" data-cs-key="' + esc(t["key"]) + '">'
                    + esc(t["label"]) + '</button>')
        if t.get("steps"):
            body = '<ol class="cs-steps">' + "".join("<li>" + _code_inline(s) + "</li>" for s in t["steps"]) + '</ol>'
        else:
            lang = ' data-lang-label="' + esc(t["lang"]) + '"' if t.get("lang") else ""
            body = '<pre class="cb"' + lang + '><code>' + esc(t["code"]) + '</code></pre>'
        note = '<p class="cs-note fine">' + _code_inline(t["note"]) + '</p>' if t.get("note") else ""
        panels.append('<div class="cs-panel" role="tabpanel" id="' + pid + '" aria-labelledby="' + tid
                      + '" data-cs-key="' + esc(t["key"]) + '" tabindex="0">'
                      + '<p class="cs-plabel">' + esc(t["label"]) + '</p>' + body + note + '</div>')
    src = ""
    if spec.get("sources"):
        src = ('<p class="cs-src fine">Checked against: '
               + " · ".join('<a href="' + esc(u) + '">' + esc(n) + '</a>' for n, u in spec["sources"]) + '</p>')
    intro = '<p class="cs-intro">' + esc(spec["intro"]) + '</p>' if spec.get("intro") else ""
    return ('<section class="code-switcher" id="code-switcher" data-code-switcher aria-labelledby="cs-' + uid + '-h">'
            '<p class="cs-k">Code Switcher · same task, different tools</p>'
            '<h2 id="cs-' + uid + '-h">' + esc(spec["title"]) + '</h2>' + intro
            + '<div class="code-tabs" role="tablist" aria-label="' + esc(spec["title"]) + '">' + "".join(tabs) + '</div>'
            + "".join(panels) + src
            + '<noscript><p class="fine">Enable JavaScript to switch between tabs; without it every variant is shown.</p></noscript>'
            + '</section>')


def recipe_switcher(rid):
    spec = SWITCHERS.get(rid)
    return code_switcher_html(spec, rid) if spec else ""


# ------------------------------------------------------------------ Architecture diagram
def _node(nid, x, y, w, h, title, sub, kind):
    cx = x + w / 2
    s = ('<g class="dg-node dg-' + kind + '" data-dg="' + nid + '" tabindex="0" role="button" aria-pressed="false">'
         '<rect class="dg-box" x="' + str(x) + '" y="' + str(y) + '" width="' + str(w) + '" height="' + str(h) + '" rx="10"/>'
         '<text class="dg-t" x="' + str(cx) + '" y="' + str(y + (24 if sub else h / 2 + 5)) + '" text-anchor="middle">' + esc(title) + '</text>')
    if sub:
        s += '<text class="dg-s" x="' + str(cx) + '" y="' + str(y + 43) + '" text-anchor="middle">' + esc(sub) + '</text>'
    return s + '</g>'


def _arrow(d, label="", lx=0, ly=0, cls=""):
    s = '<path class="dg-edge ' + cls + '" d="' + d + '" marker-end="url(#dg-arrow)"/>'
    if label:
        s += '<text class="dg-lbl" x="' + str(lx) + '" y="' + str(ly) + '" text-anchor="middle">' + esc(label) + '</text>'
    return s


CA_NODES = [
    ("signin", "Sign-in request", "A user, device or app asks for a token from Microsoft Entra ID."),
    ("signals", "Signals", "Who the user is, which app (target resource) is requested, the device and its compliance or hybrid join state, location, client app, sign-in and user risk, and the authentication context."),
    ("policies", "Conditional Access policies", "Every enabled policy (and report-only policy) whose assignments match the sign-in is evaluated. Policies combine: the sign-in must satisfy all of them."),
    ("assign", "Assignments", "Users or workload identities (include and exclude), target resources, and optionally conditions such as device platforms, locations, client apps, risk and device filter."),
    ("exclude", "Emergency access exclusion", "Two cloud-only emergency access accounts in a dedicated group, excluded from every enforced policy, so a misconfigured policy cannot lock everyone out."),
    ("grant", "Grant controls", "Block access, or grant access and require controls such as multifactor authentication, an authentication strength, a compliant device or a Microsoft Entra hybrid joined device. With several controls, require all or one of them."),
    ("session", "Session controls", "Applied after access is granted, for example sign-in frequency, persistent browser session, or app enforced restrictions."),
    ("decision", "Access decision", "Access is granted when every applicable policy is satisfied, otherwise the sign-in is blocked or challenged. In report-only mode nothing is enforced; the result is only logged in the sign-in logs."),
]


def ca_diagram_svg():
    d = ['<svg class="dg-svg" viewBox="0 0 960 470" role="group" aria-labelledby="dg-ca-title dg-ca-desc" xmlns="http://www.w3.org/2000/svg">',
         '<title id="dg-ca-title">How Conditional Access evaluates a sign-in</title>',
         '<desc id="dg-ca-desc">A sign-in request brings signals that are matched against Conditional Access policies, their assignments, grant controls and session controls, which leads to an access decision. Emergency access accounts are excluded.</desc>',
         '<defs><marker id="dg-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path class="dg-arrowhead" d="M0 0L10 5L0 10z"/></marker></defs>']
    # group box around the policy
    d.append('<rect class="dg-group" x="350" y="60" width="270" height="330" rx="14"/>')
    d.append('<text class="dg-gl" x="485" y="84" text-anchor="middle">Per matching policy</text>')
    d.append(_node("signin", 20, 190, 140, 64, "Sign-in", "request", "start"))
    d.append(_node("signals", 190, 190, 130, 64, "Signals", "user, device, app", "info"))
    d.append(_node("policies", 370, 96, 230, 52, "Conditional Access policies", "", "main"))
    d.append(_node("assign", 370, 170, 230, 56, "Assignments + conditions", "", "main"))
    d.append(_node("grant", 370, 248, 230, 56, "Grant controls", "", "main"))
    d.append(_node("session", 370, 326, 230, 52, "Session controls", "", "main"))
    d.append(_node("exclude", 660, 96, 280, 56, "Emergency access exclusion", "", "safe"))
    d.append(_node("decision", 680, 236, 250, 64, "Access decision", "grant, challenge or block", "end"))
    d.append(_arrow("M160 222H188"))
    d.append(_arrow("M320 222H366"))
    d.append(_arrow("M485 148V168"))
    d.append(_arrow("M485 226V246"))
    d.append(_arrow("M485 304V324"))
    d.append(_arrow("M660 124H604", "", 0, 0, "dg-dashed"))
    d.append(_arrow("M600 352H640V280H676"))
    d.append('<text class="dg-lbl" x="648" y="222" text-anchor="middle">result</text>')
    d.append('</svg>')
    return "".join(d)


DIAGRAMS = {
    "conditional-access-baseline-report-only-to-enforced": {
        "id": "ca-evaluation",
        "title": "How Conditional Access evaluates a sign-in",
        "lead": "Select a box (click, tap, or use Tab and Enter) to read what it means for your baseline.",
        "svg": ca_diagram_svg,
        "nodes": CA_NODES,
        "default": "policies",
        "source": ("Plan a Microsoft Entra Conditional Access deployment", "https://learn.microsoft.com/en-us/entra/identity/conditional-access/plan-conditional-access"),
    },
}


def diagram_html(slug):
    spec = DIAGRAMS.get(slug)
    if not spec:
        return ""
    data = {k: {"t": t, "d": txt} for k, t, txt in spec["nodes"]}
    src_name, src_url = spec["source"]
    buttons = "".join('<li><button type="button" class="dg-pick" data-dg-pick="' + k + '">' + esc(t) + '</button></li>'
                      for k, t, _ in spec["nodes"])
    return ('<section class="dg" id="architecture-diagram" data-diagram data-dg-default="' + spec["default"] + '" aria-labelledby="dg-h">'
            '<p class="cs-k">Interactive architecture diagram</p>'
            '<h2 id="dg-h">' + esc(spec["title"]) + '</h2><p>' + esc(spec["lead"]) + '</p>'
            '<figure class="dg-fig">' + spec["svg"]() + '</figure>'
            '<div class="dg-detail" data-dg-detail role="status" aria-live="polite"></div>'
            '<details class="dg-list"><summary>All parts as a list</summary><ul class="dg-picks">' + buttons + '</ul></details>'
            '<script type="application/json" data-dg-data>' + json.dumps(data, ensure_ascii=False).replace("</", "<\\/") + '</script>'
            '<p class="fine">Simplified overview for orientation. Source: <a href="' + esc(src_url) + '">' + esc(src_name) + '</a>.</p>'
            '</section>')


# ------------------------------------------------------------------ Client-side tools
JSON_PATH = "tools/json-formatter.html"
JWT_PATH = "tools/jwt-decoder.html"
PSB_PATH = "tools/powershell-builder.html"

TOOL_SOURCES = {
    JSON_PATH: [
        ("conditionalAccessPolicy resource type (Microsoft Graph v1.0)", "https://learn.microsoft.com/en-us/graph/api/resources/conditionalaccesspolicy?view=graph-rest-1.0"),
        ("RFC 8259: The JavaScript Object Notation (JSON) Data Interchange Format", "https://www.rfc-editor.org/rfc/rfc8259.html"),
    ],
    JWT_PATH: [
        ("Microsoft identity platform access token claims reference", "https://learn.microsoft.com/en-us/entra/identity-platform/access-token-claims-reference"),
        ("RFC 7519: JSON Web Token (JWT)", "https://www.rfc-editor.org/rfc/rfc7519.html"),
        ("RFC 4648: Base-N encodings (Base64, Base64url)", "https://www.rfc-editor.org/rfc/rfc4648.html"),
        ("RFC 4122: Universally Unique IDentifiers (UUID)", "https://www.rfc-editor.org/rfc/rfc4122.html"),
    ],
    PSB_PATH: [
        ("Connect-MgGraph (Microsoft Graph PowerShell)", "https://learn.microsoft.com/en-us/powershell/module/microsoft.graph.authentication/connect-mggraph"),
        ("Get-MgIdentityConditionalAccessPolicy", "https://learn.microsoft.com/en-us/powershell/module/microsoft.graph.identity.signins/get-mgidentityconditionalaccesspolicy"),
        ("Get-MgDeviceManagementManagedDevice", "https://learn.microsoft.com/en-us/powershell/module/microsoft.graph.devicemanagement/get-mgdevicemanagementmanageddevice"),
        ("List userRegistrationDetails (Microsoft Graph v1.0)", "https://learn.microsoft.com/en-us/graph/api/authenticationmethodsroot-list-userregistrationdetails?view=graph-rest-1.0"),
        ("Get-MgSubscribedSku", "https://learn.microsoft.com/en-us/powershell/module/microsoft.graph.identity.directorymanagement/get-mgsubscribedsku"),
        ("Set-MgUserLicense (supports -WhatIf)", "https://learn.microsoft.com/en-us/powershell/module/microsoft.graph.users.actions/set-mguserlicense"),
    ],
}

PRIVACY = ('<aside class="co co-info tl-privacy" id="privacy"><p class="co-h">&#128274; Runs 100% locally in your browser — nothing leaves your device</p>'
           '<p>Everything you type or paste is processed by JavaScript on this page only. Nothing is uploaded, stored on a server or added to the page address. '
           'The page makes no network requests for your input.</p></aside>')


def _dates(fmt_date):
    return ('<p class="pd"><span><b>Published</b> <time datetime="' + VERIFIED + '">' + fmt_date(VERIFIED) + '</time></span>'
            '<span><b>Last verified</b> <time datetime="' + VERIFIED + '">' + fmt_date(VERIFIED) + '</time></span><a href="#sources">Sources</a></p>')


def _sources(path):
    return '<section class="st" id="sources"><h2>Sources</h2><ul class="st-l">' + "".join(
        '<li><a href="' + u + '">' + esc(t) + '</a></li>' for t, u in TOOL_SOURCES[path]) + '</ul></section>'


def _hero(T, rel, path, kicker, title, lead):
    crumbs = [("Home", rel + "index.html"), ("Tools", rel + "tools/index.html"), (title, None)]
    return T.page_hero(rel, T.crumbs_dark(rel, path, crumbs), T.icon("shield") + kicker, esc(title), lead, kind="page")


def _others(rel, here):
    items = [(JSON_PATH, "JSON Formatter &amp; Validator", "Format, minify, validate and sort keys, with Microsoft 365 examples."),
             (JWT_PATH, "JWT, Base64 &amp; GUID Inspector", "Decode Entra ID tokens locally, convert Base64 and generate GUIDs."),
             (PSB_PATH, "PowerShell &amp; Graph Snippet Builder", "Build ready-to-review Microsoft Graph PowerShell scripts."),
             ("tools/mail-dns-checker.html", "Mail DNS checker", "MX, SPF, DMARC, DKIM, MTA-STS, TLS-RPT and CAA, graded in your browser.")]
    return ('<section class="ap-promo" aria-labelledby="p3-more-h"><p class="sec-k" id="p3-more-h">More tools · run in your browser</p><div class="ap-pg">'
            + "".join('<a class="ap-pc" href="' + rel + p + '"><strong>' + t + '</strong><span>' + d + '</span></a>' for p, t, d in items if p != here)
            + '</div></section>')


def _shell(T, rel, path, kicker, title, lead, inner, script, fmt_date, signup):
    return (_hero(T, rel, path, kicker, title, lead)
            + '<main class="wrap pg"><article class="doc ap p3-tool">' + _dates(fmt_date) + PRIVACY + inner
            + _sources(path) + _others(rel, path) + '</article>'
            + '<script src="' + rel + 'assets/' + script + '" defer></script>' + signup(rel, path.split("/")[-1][:-5]) + '</main>')


def json_body(T, rel, fmt_date, signup):
    inner = (
        '<div class="p3-examples" role="group" aria-label="Load a Microsoft 365 example"><span class="p3-lbl">Examples:</span>'
        '<button type="button" class="btn" data-jf-example="ca">Conditional Access policy JSON</button>'
        '<button type="button" class="btn" data-jf-example="oma">Intune custom profile (OMA-URI) JSON</button>'
        '<button type="button" class="btn" data-jf-example="graph">Graph API response</button></div>'
        '<div class="p3-grid">'
        '<div class="p3-col"><label for="jf-in">Input JSON</label>'
        '<textarea id="jf-in" class="p3-ta" spellcheck="false" autocapitalize="off" rows="18" placeholder="Paste JSON here"></textarea></div>'
        '<div class="p3-col"><label for="jf-out">Output</label>'
        '<textarea id="jf-out" class="p3-ta" spellcheck="false" readonly rows="18" aria-describedby="jf-status"></textarea></div>'
        '</div>'
        '<div class="p3-bar">'
        '<fieldset class="p3-indent"><legend class="sr">Indentation</legend><span aria-hidden="true">Indent:</span>'
        '<label><input type="radio" name="jf-indent" value="2" checked> 2 spaces</label>'
        '<label><input type="radio" name="jf-indent" value="4"> 4 spaces</label></fieldset>'
        '<button type="button" class="btn p" id="jf-format">Format</button>'
        '<button type="button" class="btn" id="jf-minify">Minify</button>'
        '<button type="button" class="btn" id="jf-validate">Validate</button>'
        '<button type="button" class="btn" id="jf-sort">Sort keys</button>'
        '<button type="button" class="btn" id="jf-copy">Copy output</button>'
        '<button type="button" class="btn" id="jf-download">Download .json</button>'
        '<button type="button" class="btn" id="jf-clear">Clear</button>'
        '</div>'
        '<p class="p3-status" id="jf-status" role="status" aria-live="polite"></p>'
        '<section class="ap-how"><h2 id="how-it-works">How it works</h2><ul>'
        '<li><b>Format</b> pretty-prints with 2 or 4 spaces. <b>Minify</b> removes all optional whitespace. <b>Sort keys</b> sorts object keys alphabetically at every level (array order is kept).</li>'
        '<li><b>Validate</b> uses a strict JSON parser (RFC 8259): no comments, no trailing commas, no single quotes. Errors show the exact line and column.</li>'
        '<li>The examples are illustrative shapes based on the documented property names. Replace placeholder IDs with values from your own tenant.</li>'
        '</ul></section>')
    return _shell(T, rel, JSON_PATH, "Interactive tool · Microsoft 365 admin", "JSON Formatter &amp; Validator",
                  "Format, minify, validate and sort JSON for Conditional Access, Intune and Microsoft Graph, with exact line and column for every error. Runs entirely in your browser.",
                  inner, "json-formatter.js", fmt_date, signup)


def jwt_body(T, rel, fmt_date, signup):
    inner = (
        '<section class="p3-sec" aria-labelledby="jwt-h"><h2 id="jwt-h">JWT decoder</h2>'
        '<aside class="co co-warn"><p class="co-h">Decoding is not verification</p><p>This tool only decodes the header and payload, which anyone can read. '
        'It does <b>not</b> check the signature, so a decoded token proves nothing about who issued it. Never paste real production tokens into tools you do not trust; this page keeps them in your browser.</p></aside>'
        '<label for="jwt-in">JSON Web Token (access token or ID token)</label>'
        '<textarea id="jwt-in" class="p3-ta p3-ta-sm" spellcheck="false" rows="5" placeholder="eyJ0eXAiOiJKV1QiLCJhbGciOi..."></textarea>'
        '<div class="p3-bar"><button type="button" class="btn p" id="jwt-decode">Decode</button>'
        '<button type="button" class="btn" id="jwt-sample">Load sample token</button>'
        '<button type="button" class="btn" id="jwt-clear">Clear</button></div>'
        '<p class="p3-status" id="jwt-status" role="status" aria-live="polite"></p>'
        '<div id="jwt-out" class="p3-out" hidden>'
        '<div class="p3-grid"><div class="p3-col"><h3>Header</h3><pre class="cb" data-lang-label="JSON"><code id="jwt-header"></code></pre></div>'
        '<div class="p3-col"><h3>Payload</h3><pre class="cb" data-lang-label="JSON"><code id="jwt-payload"></code></pre></div></div>'
        '<h3>Claims</h3><div class="p3-tablewrap"><table class="p3-table" id="jwt-claims"><thead><tr><th scope="col">Claim</th><th scope="col">Value</th><th scope="col">Meaning</th></tr></thead><tbody></tbody></table></div>'
        '<p class="fine" id="jwt-sig"></p></div></section>'
        '<section class="p3-sec" aria-labelledby="b64-h"><h2 id="b64-h">Base64 encode / decode</h2>'
        '<div class="p3-grid"><div class="p3-col"><label for="b64-text">Text (UTF-8)</label><textarea id="b64-text" class="p3-ta p3-ta-sm" spellcheck="false" rows="5"></textarea></div>'
        '<div class="p3-col"><label for="b64-code">Base64</label><textarea id="b64-code" class="p3-ta p3-ta-sm" spellcheck="false" rows="5"></textarea></div></div>'
        '<div class="p3-bar"><label class="p3-check"><input type="checkbox" id="b64-url"> Base64url (- and _, no padding)</label>'
        '<button type="button" class="btn p" id="b64-encode">Encode text → Base64</button>'
        '<button type="button" class="btn" id="b64-decode">Decode Base64 → text</button></div>'
        '<p class="p3-status" id="b64-status" role="status" aria-live="polite"></p></section>'
        '<section class="p3-sec" aria-labelledby="guid-h"><h2 id="guid-h">GUID / UUID v4 generator</h2>'
        '<div class="p3-bar"><label for="guid-n">How many</label><input type="number" id="guid-n" class="p3-num" min="1" max="100" value="5">'
        '<label class="p3-check"><input type="checkbox" id="guid-upper"> Uppercase</label>'
        '<label class="p3-check"><input type="checkbox" id="guid-braces"> {Braces}</label>'
        '<button type="button" class="btn p" id="guid-gen">Generate</button>'
        '<button type="button" class="btn" id="guid-copy">Copy all</button></div>'
        '<textarea id="guid-out" class="p3-ta p3-ta-sm" readonly rows="5" aria-label="Generated GUIDs"></textarea>'
        '<p class="fine">Generated with <code>crypto.randomUUID()</code>, the browser\'s cryptographically secure random generator. Useful for placeholder IDs in test scripts and documentation.</p></section>')
    return _shell(T, rel, JWT_PATH, "Interactive tool · Microsoft Entra ID", "JWT, Base64 &amp; GUID Inspector",
                  "Decode Microsoft Entra ID JSON Web Tokens with claim explanations and expiry status, convert Base64 (UTF-8 safe) and generate random GUIDs. Everything stays in your browser.",
                  inner, "jwt-inspector.js", fmt_date, signup)


def psb_body(T, rel, fmt_date, signup):
    inner = (
        '<div class="p3-builder">'
        '<form class="ap-form p3-form" id="psb-form" autocomplete="off">'
        '<div class="ap-f"><label for="psb-recipe">Task</label><select id="psb-recipe"></select></div>'
        '<div id="psb-opts"></div>'
        '</form>'
        '<div class="p3-result"><div class="p3-reshead"><h2 id="psb-out-h">Generated script</h2>'
        '<div class="p3-bar"><button type="button" class="btn p" id="psb-copy">Copy</button>'
        '<button type="button" class="btn" id="psb-download">Download .ps1</button></div></div>'
        '<pre class="cb" data-lang-label="PowerShell" aria-labelledby="psb-out-h"><code id="psb-code"></code></pre>'
        '<p class="p3-status" id="psb-status" role="status" aria-live="polite"></p>'
        '<div id="psb-notes" class="p3-notes"></div></div></div>'
        '<section class="ap-how"><h2 id="review">Before you run it</h2><ul>'
        '<li>Read the script and test it in a pilot or test tenant first. The recipes only read data, except license assignment, which changes the user.</li>'
        '<li>Sign in with the least-privileged role that has the listed permission. The generated script runs on your own computer; nothing is executed here.</li>'
        '<li><code>-WhatIf</code> is offered only for <code>Set-MgUserLicense</code>, which supports it. Read-only cmdlets do not change anything, so they have no <code>-WhatIf</code>.</li>'
        '</ul></section>')
    return _shell(T, rel, PSB_PATH, "Interactive tool · PowerShell &amp; Microsoft Graph", "PowerShell &amp; Graph Snippet Builder",
                  "Pick a common Microsoft Graph PowerShell task, set the options, and get a ready-to-review script with the right Connect-MgGraph scopes, filters and CSV export.",
                  inner, "ps-builder.js", fmt_date, signup)


def build(page, fmt_date, signup, SITE_NAME):
    import build_trust as T
    pages = [
        page(JSON_PATH, "JSON Formatter & Validator for Microsoft 365 admins | " + SITE_NAME,
             "Format, minify, validate and sort JSON for Conditional Access, Intune and Microsoft Graph in your browser, with exact line and column errors.",
             lambda rel: json_body(T, rel, fmt_date, signup)),
        page(JWT_PATH, "JWT decoder, Base64 and GUID generator for Entra ID | " + SITE_NAME,
             "Decode Microsoft Entra ID JWT tokens locally with claim explanations and expiry status, convert Base64 safely for UTF-8, and generate random GUIDs.",
             lambda rel: jwt_body(T, rel, fmt_date, signup)),
        page(PSB_PATH, "PowerShell & Graph snippet builder for Microsoft 365 | " + SITE_NAME,
             "Build ready-to-review Microsoft Graph PowerShell scripts: connect with the right scopes, list Conditional Access policies, export Intune devices and licenses.",
             lambda rel: psb_body(T, rel, fmt_date, signup)),
    ]
    print("UX Pack 3 tools: " + str(len(pages)) + " pages")
    return pages


def search_docs():
    return [
        {"t": "JSON Formatter & Validator", "k": "Tool", "c": "Microsoft 365 admin", "u": JSON_PATH,
         "s": "Format, minify, validate and sort JSON for Conditional Access, Intune and Microsoft Graph in your browser, with exact line and column errors.",
         "x": "json formatter validator beautify pretty print minify lint sort keys conditional access intune oma-uri graph api response"},
        {"t": "JWT, Base64 & GUID Inspector", "k": "Tool", "c": "Microsoft Entra ID", "u": JWT_PATH,
         "s": "Decode Microsoft Entra ID JWT tokens locally with claim explanations and expiry status, convert Base64 and generate random GUIDs.",
         "x": "jwt decoder token claims tid oid upn scp roles aud exp iat base64 base64url guid uuid generator entra access token"},
        {"t": "PowerShell & Graph Snippet Builder", "k": "Tool", "c": "PowerShell & Microsoft Graph", "u": PSB_PATH,
         "s": "Build ready-to-review Microsoft Graph PowerShell scripts: connect with the right scopes, list Conditional Access policies, export Intune devices and licenses.",
         "x": "powershell builder generator snippet graph connect-mggraph scopes conditional access policies intune devices mfa registration license consumption whatif csv export ps1"},
    ]
