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
from html import escape as E, unescape as U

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
    # ---- UX Pack 4: four more recipes ----
    "ca-break-glass": {
        "title": "Check emergency access exclusions: portal, PowerShell or Graph",
        "intro": "See which Conditional Access policies exclude groups, so you can confirm the emergency access group is excluded from every enforced policy.",
        "tabs": [
            {"key": "portal", "label": "Portal", "steps": [
                "Microsoft Entra admin center > Entra ID > Conditional Access > Policies.",
                "Open each policy with state On, go to Users > Exclude and check that the emergency access group is listed.",
                "Also check assignments that target directory roles or all users: those policies apply to emergency access accounts unless the group is excluded.",
            ]},
            {"key": "powershell", "label": "PowerShell", "lang": "PowerShell", "code": _code("ca-check-emergency-exclusions"),
             "note": "Every policy in state enabled should list the emergency access group's object ID under ExcludedGroups. Report-only policies don't need the exclusion."},
            {"key": "graph", "label": "Graph", "lang": "HTTP",
             "code": "GET https://graph.microsoft.com/v1.0/identity/conditionalAccess/policies\n\n# Delegated or application permission: Policy.Read.All\n# For each policy, compare conditions.users.excludeGroups with the emergency access group's object ID",
             "note": "Read-only. Resolve group object IDs to names with GET /v1.0/groups/{id} (GroupMember.Read.All or Group.Read.All)."},
        ],
        "sources": [
            ("List conditionalAccessPolicies (Microsoft Graph v1.0)", "https://learn.microsoft.com/en-us/graph/api/conditionalaccessroot-list-policies?view=graph-rest-1.0"),
            ("Manage emergency access accounts in Microsoft Entra ID", "https://learn.microsoft.com/en-us/entra/identity/role-based-access-control/security-emergency-access"),
        ],
    },
    "pim-least-privilege-daily-ops": {
        "title": "Inventory active role assignments: portal, PowerShell or Graph",
        "intro": "The first step of the recipe is an inventory of every Microsoft Entra role assignment. Here is the same inventory in the admin center, with Microsoft Graph PowerShell and as a Graph request.",
        "tabs": [
            {"key": "portal", "label": "Portal", "steps": [
                "Microsoft Entra admin center > Entra ID > Roles & admins > Roles & admins, open a role and read the Assignments tab (Active assignments and Eligible assignments).",
                "Or: ID Governance > Privileged Identity Management > Microsoft Entra roles > Roles, which shows active and eligible assignments per role.",
                "Flag roles marked Privileged and count Global Administrator assignments.",
            ]},
            {"key": "powershell", "label": "PowerShell", "lang": "PowerShell", "code": _code("graph-privileged-role-assignments"),
             "note": "Shows active assignments only. PIM-eligible assignments that aren't activated don't appear here; list them with Get-MgRoleManagementDirectoryRoleEligibilityScheduleInstance."},
            {"key": "graph", "label": "Graph", "lang": "HTTP",
             "code": "GET https://graph.microsoft.com/v1.0/roleManagement/directory/roleAssignments?$expand=principal\n\n# Permission: RoleManagement.Read.Directory\n\n# Eligible (not necessarily active) PIM assignments:\nGET https://graph.microsoft.com/v1.0/roleManagement/directory/roleEligibilityScheduleInstances",
             "note": "DirectoryScopeId '/' means tenant-wide; anything else is scoped, for example to an administrative unit."},
        ],
        "sources": [
            ("List unifiedRoleAssignments (Microsoft Graph v1.0)", "https://learn.microsoft.com/en-us/graph/api/rbacapplication-list-roleassignments?view=graph-rest-1.0"),
            ("List roleEligibilityScheduleInstances (Microsoft Graph v1.0)", "https://learn.microsoft.com/en-us/graph/api/rbacapplication-list-roleeligibilityscheduleinstances?view=graph-rest-1.0"),
        ],
    },
    "autopilot-register-hash-corporate-identifiers": {
        "title": "Verify Autopilot registrations: portal, PowerShell or Graph",
        "intro": "After an import, confirm that each device is registered with the intended group tag and profile.",
        "tabs": [
            {"key": "portal", "label": "Portal", "steps": [
                "Intune admin center > Devices > Windows > Enrollment > Windows Autopilot > Devices.",
                "Search for the serial number and check Group tag and Profile status. Use Sync if newly imported rows don't appear yet.",
            ]},
            {"key": "powershell", "label": "PowerShell", "lang": "PowerShell", "code": _code("autopilot-device-inventory"),
             "note": "Exports every registered Autopilot device with serial number, group tag and enrollment state to CSV."},
            {"key": "graph", "label": "Graph", "lang": "HTTP",
             "code": "GET https://graph.microsoft.com/v1.0/deviceManagement/windowsAutopilotDeviceIdentities\n\n# Permission: DeviceManagementServiceConfig.Read.All\n# Filter on one serial number:\nGET https://graph.microsoft.com/v1.0/deviceManagement/windowsAutopilotDeviceIdentities?$filter=contains(serialNumber,'SERIAL')",
             "note": "Check groupTag and deploymentProfile assignment for each returned device."},
        ],
        "sources": [
            ("List windowsAutopilotDeviceIdentities (Microsoft Graph v1.0)", "https://learn.microsoft.com/en-us/graph/api/intune-enrollment-windowsautopilotdeviceidentity-list?view=graph-rest-1.0"),
            ("Get-MgDeviceManagementWindowsAutopilotDeviceIdentity", "https://learn.microsoft.com/en-us/powershell/module/microsoft.graph.devicemanagement.enrollment/get-mgdevicemanagementwindowsautopilotdeviceidentity"),
        ],
    },
    "copilot-usage-graph": {
        "title": "Copilot usage report: portal, PowerShell or Graph",
        "intro": "Get per-user Microsoft 365 Copilot activity from the admin center report or from the Microsoft Graph reports API.",
        "tabs": [
            {"key": "portal", "label": "Portal", "steps": [
                "Microsoft 365 admin center > Reports > Usage > Microsoft 365 Copilot.",
                "Review active users and last activity date; export the report if you need the per-user list.",
            ]},
            {"key": "powershell", "label": "PowerShell", "lang": "PowerShell", "code": _code("graph-copilot-usage-csv"),
             "note": "Delegated use needs Reports.Read.All plus a report-reading role such as Reports Reader or AI Administrator. If report anonymization is on, user names are concealed."},
            {"key": "graph", "label": "Graph", "lang": "HTTP",
             "code": "GET https://graph.microsoft.com/v1.0/copilot/reports/getMicrosoft365CopilotUsageUserDetail(period='D28')\n\n# Permission: Reports.Read.All\n# v1.0 returns a CSV stream. Periods: D7, D28, D90, D180, ALL (default report version v2).",
             "note": "Also available: getMicrosoft365CopilotUsageUserCountSummary and getMicrosoft365CopilotUsageUserCountTrend with the same period values."},
        ],
        "sources": [
            ("getMicrosoft365CopilotUsageUserDetail (Microsoft Graph v1.0)", "https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/api/admin-settings/reports/copilotreportroot-getmicrosoft365copilotusageuserdetail"),
        ],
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
            '<figure class="dg-fig">' + (spec["svg"]().replace('<svg class="dg-svg"', '<svg class="dg-svg dg-svg-d"', 1) if spec.get("svg_mobile") else spec["svg"]()) + (spec["svg_mobile"]() if spec.get("svg_mobile") else "") + '</figure>'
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
    return T.page_hero(rel, T.crumbs_dark(rel, path, crumbs), T.icon("shield") + kicker, esc(U(title)), lead, kind="page")  # title may already be HTML-escaped: never double-escape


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


# ------------------------------------------------------------------ UX Pack 4: more architecture diagrams
def _svg_open(sid, title, desc):
    return ['<svg class="dg-svg" viewBox="0 0 960 470" role="group" aria-labelledby="dg-' + sid + '-title dg-' + sid + '-desc" xmlns="http://www.w3.org/2000/svg">',
            '<title id="dg-' + sid + '-title">' + esc(title) + '</title>',
            '<desc id="dg-' + sid + '-desc">' + esc(desc) + '</desc>',
            '<defs><marker id="dg-arrow-' + sid + '" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path class="dg-arrowhead" d="M0 0L10 5L0 10z"/></marker></defs>']


def _arrow4(sid, d, label="", lx=0, ly=0, cls=""):
    s = '<path class="dg-edge ' + cls + '" d="' + d + '" marker-end="url(#dg-arrow-' + sid + ')"/>'
    if label:
        s += '<text class="dg-lbl" x="' + str(lx) + '" y="' + str(ly) + '" text-anchor="middle">' + esc(label) + '</text>'
    return s


def _group(x, y, w, h, label, lx, ly):
    return ('<rect class="dg-group" x="' + str(x) + '" y="' + str(y) + '" width="' + str(w) + '" height="' + str(h) + '" rx="14"/>'
            '<text class="dg-gl" x="' + str(lx) + '" y="' + str(ly) + '" text-anchor="middle">' + esc(label) + '</text>')


def _mv(sid, title, desc, height):
    return ['<svg class="dg-svg dg-svg-m" viewBox="0 0 360 ' + str(height) + '" role="group" aria-labelledby="dg-' + sid + '-mtitle dg-' + sid + '-mdesc" xmlns="http://www.w3.org/2000/svg">',
            '<title id="dg-' + sid + '-mtitle">' + esc(title) + '</title>',
            '<desc id="dg-' + sid + '-mdesc">' + esc(desc) + '</desc>',
            '<defs><marker id="dg-arrow-' + sid + '-m" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path class="dg-arrowhead" d="M0 0L10 5L0 10z"/></marker></defs>']


def _marrow(sid, d, cls=""):
    return '<path class="dg-edge ' + cls + '" d="' + d + '" marker-end="url(#dg-arrow-' + sid + '-m)"/>'


INTUNE_NODES = [
    ("device", "Device", "A Windows, macOS, iOS/iPadOS or Android device that should be managed. Corporate devices can be enrolled automatically (Windows Autopilot, Apple automated device enrollment, Android Enterprise); users can also enroll their own device from Company Portal."),
    ("identity", "Microsoft Entra ID", "Enrollment needs a Microsoft Entra ID user who is allowed to enroll and has an Intune license. Device enrollment restrictions decide which platforms and ownership types are allowed."),
    ("enroll", "Intune enrollment", "The device registers with Microsoft Intune and gets a management certificate and the Intune management extension or Company Portal, depending on platform. From now on it checks in with Intune regularly."),
    ("policies", "Configuration and compliance policies", "Intune delivers configuration profiles (settings) and a compliance policy (rules such as encryption, minimum OS version, antivirus or password) to the enrolled device."),
    ("evaluate", "Compliance evaluation", "The device reports its settings and Intune evaluates them against the compliance policy. The result is compliant, not compliant, or in grace period. Compliance policy settings also define what happens to devices that are not evaluated."),
    ("state", "Device compliance state", "The compliance state is written to the device object in Microsoft Entra ID, where Conditional Access can use it."),
    ("ca", "Conditional Access", "A Conditional Access policy with the grant control 'Require device to be marked as compliant' checks the compliance state at sign-in."),
    ("access", "Access to company resources", "A compliant device can satisfy the grant and gets access (if all other policies are met). A non-compliant device is blocked from resources protected by that policy until it becomes compliant again."),
    ("actions", "Actions for noncompliance", "Compliance policies can notify the user, mark the device not compliant after a grace period, or remotely lock it. Users see the reason in Company Portal and can fix it."),
]


def intune_diagram_svg():
    s = "intune"
    d = _svg_open(s, "Intune device enrollment and compliance flow",
                  "A device enrolls in Microsoft Intune with a Microsoft Entra ID identity, receives configuration and compliance policies, and its compliance state is used by Conditional Access to allow or block access.")
    d.append(_group(330, 40, 300, 250, "Microsoft Intune", 480, 64))
    d.append(_node("device", 20, 110, 140, 64, "Device", "corporate or BYOD", "start"))
    d.append(_node("identity", 20, 300, 140, 64, "Microsoft", "Entra ID user", "info"))
    d.append(_node("enroll", 190, 110, 130, 64, "Intune", "enrollment", "main"))
    d.append(_node("policies", 350, 80, 260, 56, "Configuration + compliance", "policies", "main"))
    d.append(_node("evaluate", 350, 160, 260, 52, "Compliance evaluation", "", "main"))
    d.append(_node("state", 350, 228, 260, 48, "Device compliance state", "", "main"))
    d.append(_node("actions", 350, 340, 260, 56, "Actions for noncompliance", "", "safe"))
    d.append(_node("ca", 680, 170, 250, 60, "Conditional Access", "require compliant device", "main"))
    d.append(_node("access", 680, 300, 250, 64, "Access to company", "resources", "end"))
    d.append(_arrow4(s, "M160 142H188"))
    d.append(_arrow4(s, "M90 300V240H240V176"))
    d.append(_arrow4(s, "M320 142H346"))
    d.append(_arrow4(s, "M480 136V158"))
    d.append(_arrow4(s, "M480 212V226"))
    d.append(_arrow4(s, "M610 252H650V200H678"))
    d.append(_arrow4(s, "M805 230V298"))
    d.append(_arrow4(s, "M480 276V338", "", 0, 0, "dg-dashed"))
    d.append('</svg>')
    return "".join(d)


PRMFA_NODES = [
    ("user", "User signs in", "A user signs in to an app protected by Microsoft Entra ID."),
    ("methods", "Authentication methods policy", "Decides which methods users can register and use: for example passkeys (FIDO2), Windows Hello for Business, certificate-based authentication, Microsoft Authenticator, SMS or voice. Phishing-resistant methods must be enabled for the users who need them."),
    ("register", "Register a phishing-resistant method", "The user registers a passkey (FIDO2 security key or passkey in Microsoft Authenticator), sets up Windows Hello for Business, or receives a certificate for certificate-based authentication. A Temporary Access Pass helps users bootstrap registration without a password."),
    ("ca", "Conditional Access policy", "A policy targets the users and resources and uses the grant control 'Require authentication strength'."),
    ("strength", "Phishing-resistant MFA strength", "The built-in phishing-resistant MFA authentication strength accepts only Windows Hello for Business, FIDO2/passkeys and multifactor certificate-based authentication."),
    ("challenge", "Phishing-resistant challenge", "The user must sign in with one of the allowed methods. Methods such as SMS, voice or push notifications do not satisfy this strength."),
    ("token", "Access granted", "When the strength is satisfied, Microsoft Entra ID issues the token and access is granted (if all other policies are met)."),
    ("blocked", "Registration required or blocked", "A user without an allowed method cannot satisfy the policy and must register one. Roll out in report-only mode first and exclude emergency access accounts."),
]


def prmfa_diagram_svg():
    s = "prmfa"
    d = _svg_open(s, "Phishing-resistant MFA in Microsoft Entra ID",
                  "The authentication methods policy and registration decide which methods a user has; a Conditional Access policy with the phishing-resistant MFA authentication strength requires one of those methods at sign-in.")
    d.append(_group(330, 30, 300, 180, "Registration", 480, 54))
    d.append(_group(330, 240, 300, 200, "Sign-in enforcement", 480, 264))
    d.append(_node("methods", 350, 66, 260, 56, "Authentication methods", "policy", "main"))
    d.append(_node("register", 350, 138, 260, 58, "Register passkey, WHfB", "or certificate", "main"))
    d.append(_node("user", 20, 300, 140, 64, "User signs in", "", "start"))
    d.append(_node("ca", 190, 300, 130, 64, "Conditional", "Access policy", "main"))
    d.append(_node("strength", 350, 276, 260, 56, "Authentication strength", "phishing-resistant MFA", "main"))
    d.append(_node("challenge", 350, 352, 260, 60, "Phishing-resistant", "challenge", "main"))
    d.append(_node("token", 680, 276, 250, 60, "Access granted", "", "end"))
    d.append(_node("blocked", 680, 356, 250, 60, "Register method", "or access blocked", "safe"))
    d.append(_arrow4(s, "M480 122V136"))
    d.append(_arrow4(s, "M160 332H188"))
    d.append(_arrow4(s, "M320 332H346"))
    d.append(_arrow4(s, "M480 332V350"))
    d.append(_arrow4(s, "M610 196V240V276H614", "", 0, 0, "dg-dashed"))
    d.append(_arrow4(s, "M610 382H640V306H678"))
    d.append(_arrow4(s, "M610 400H640V386H678", "", 0, 0, "dg-dashed"))
    d.append('</svg>')
    return "".join(d)


PIM_NODES = [
    ("admin", "Administrator", "A person who needs admin rights sometimes, not all the time."),
    ("eligible", "Eligible role assignment", "In Microsoft Entra Privileged Identity Management (PIM) the admin is eligible for a role instead of holding it permanently (standing access)."),
    ("activate", "Activation request", "The admin activates the role in PIM for a limited time and gives a justification."),
    ("controls", "Activation controls", "Role settings can require multifactor authentication or a Conditional Access authentication context, justification, ticket information and approval before activation."),
    ("approval", "Approval (optional)", "If approval is required, designated approvers approve or deny the request. Set at least two approvers per role."),
    ("active", "Time-bound active assignment", "The role is active for the configured maximum duration and then expires automatically."),
    ("audit", "PIM audit history and alerts", "Activations, approvals and changes are recorded in the PIM audit history, and PIM security alerts flag risky configurations."),
    ("bg", "Emergency access accounts", "Two cloud-only emergency access accounts keep a permanent Global Administrator assignment outside PIM, use phishing-resistant methods and are excluded from Conditional Access policies, so the tenant stays recoverable."),
    ("monitor", "Monitor and review", "Alert on every sign-in by emergency access accounts, test them regularly, and review privileged access regularly."),
]


def pim_diagram_svg():
    s = "pim"
    d = _svg_open(s, "Privileged access with PIM and emergency access accounts",
                  "An administrator is eligible in PIM, activates the role with controls and optional approval, gets a time-bound active assignment, and everything is audited; emergency access accounts stay permanently active as a safety net.")
    d.append(_group(330, 40, 300, 320, "Microsoft Entra PIM", 480, 64))
    d.append(_node("admin", 20, 110, 140, 64, "Administrator", "", "start"))
    d.append(_node("eligible", 190, 110, 130, 64, "Eligible role", "assignment", "main"))
    d.append(_node("activate", 350, 76, 260, 50, "Activation request", "", "main"))
    d.append(_node("controls", 350, 142, 260, 52, "Activation controls", "MFA, justification", "main"))
    d.append(_node("approval", 350, 210, 260, 50, "Approval (optional)", "", "main"))
    d.append(_node("active", 350, 276, 260, 60, "Time-bound active", "assignment", "end"))
    d.append(_node("audit", 680, 276, 250, 60, "PIM audit history", "and alerts", "info"))
    d.append(_node("bg", 20, 300, 300, 64, "Emergency access accounts", "permanent, outside PIM", "safe"))
    d.append(_node("monitor", 680, 110, 250, 60, "Monitor and review", "", "info"))
    d.append(_arrow4(s, "M160 142H188"))
    d.append(_arrow4(s, "M320 142H346"))
    d.append(_arrow4(s, "M480 126V140"))
    d.append(_arrow4(s, "M480 194V208"))
    d.append(_arrow4(s, "M480 260V274"))
    d.append(_arrow4(s, "M610 306H678"))
    d.append(_arrow4(s, "M805 276V172"))
    d.append(_arrow4(s, "M320 332H660V322H678", "", 0, 0, "dg-dashed"))
    d.append('</svg>')
    return "".join(d)


def intune_diagram_svg_mobile():
    s = "intune"
    d = _mv(s, "Intune device enrollment and compliance flow",
            "A device enrolls in Microsoft Intune with a Microsoft Entra ID identity, receives configuration and compliance policies, and its compliance state is used by Conditional Access to allow or block access.", 830)
    d.append(_group(12, 252, 336, 374, "Microsoft Intune", 62, 268))
    d.append(_node("device", 40, 16, 280, 60, "Device", "corporate or BYOD", "start"))
    d.append(_node("identity", 40, 104, 280, 60, "Microsoft Entra ID", "user allowed to enroll", "info"))
    d.append(_node("enroll", 40, 192, 280, 56, "Intune enrollment", "", "main"))
    d.append(_node("policies", 40, 272, 280, 60, "Configuration + compliance", "policies", "main"))
    d.append(_node("evaluate", 40, 358, 280, 56, "Compliance evaluation", "", "main"))
    d.append(_node("state", 40, 440, 280, 56, "Device compliance state", "", "main"))
    d.append(_node("actions", 40, 522, 280, 60, "Actions for noncompliance", "", "safe"))
    d.append(_node("ca", 40, 660, 280, 60, "Conditional Access", "require compliant device", "main"))
    d.append(_node("access", 40, 748, 280, 60, "Access to company", "resources", "end"))
    for y1, y2 in ((76, 102), (164, 190), (248, 270), (332, 356), (414, 438), (496, 520), (582, 658), (720, 746)):
        d.append(_marrow(s, "M180 " + str(y1) + "V" + str(y2), "dg-dashed" if y1 == 496 else ""))
    d.append('</svg>')
    return "".join(d)


def prmfa_diagram_svg_mobile():
    s = "prmfa"
    d = _mv(s, "Phishing-resistant MFA in Microsoft Entra ID",
            "The authentication methods policy and registration decide which methods a user has; a Conditional Access policy with the phishing-resistant MFA authentication strength requires one of those methods at sign-in.", 810)
    d.append(_group(12, 16, 336, 214, "Registration", 180, 38))
    d.append(_group(12, 262, 336, 532, "Sign-in enforcement", 180, 284))
    d.append(_node("methods", 40, 52, 280, 60, "Authentication methods", "policy", "main"))
    d.append(_node("register", 40, 140, 280, 60, "Register passkey, WHfB", "or certificate", "main"))
    d.append(_node("user", 40, 298, 280, 56, "User signs in", "", "start"))
    d.append(_node("ca", 40, 382, 280, 60, "Conditional Access policy", "require authentication strength", "main"))
    d.append(_node("strength", 40, 470, 280, 60, "Authentication strength", "phishing-resistant MFA", "main"))
    d.append(_node("challenge", 40, 558, 280, 60, "Phishing-resistant", "challenge", "main"))
    d.append(_node("token", 40, 646, 280, 56, "Access granted", "", "end"))
    d.append(_node("blocked", 40, 730, 280, 60, "Register method", "or access blocked", "safe"))
    d.append(_marrow(s, "M180 112V138"))
    d.append(_marrow(s, "M300 200V236H340V500H322", "dg-dashed"))
    for y1, y2 in ((354, 380), (442, 468), (530, 556), (618, 644), (702, 728)):
        d.append(_marrow(s, "M180 " + str(y1) + "V" + str(y2)))
    d.append('</svg>')
    return "".join(d)


def pim_diagram_svg_mobile():
    s = "pim"
    d = _mv(s, "Privileged access with PIM and emergency access accounts",
            "An administrator is eligible in PIM, activates the role with controls and optional approval, gets a time-bound active assignment, and everything is audited; emergency access accounts stay permanently active as a safety net.", 866)
    d.append(_group(12, 176, 336, 490, "Microsoft Entra PIM", 70, 190))
    d.append(_node("admin", 40, 16, 280, 56, "Administrator", "", "start"))
    d.append(_node("eligible", 40, 100, 280, 60, "Eligible role", "assignment", "main"))
    d.append(_node("activate", 40, 228, 280, 56, "Activation request", "", "main"))
    d.append(_node("controls", 40, 312, 280, 60, "Activation controls", "MFA, justification", "main"))
    d.append(_node("approval", 40, 400, 280, 56, "Approval (optional)", "", "main"))
    d.append(_node("active", 40, 484, 280, 60, "Time-bound active", "assignment", "end"))
    d.append(_node("audit", 40, 572, 280, 60, "PIM audit history", "and alerts", "info"))
    d.append(_node("bg", 40, 700, 280, 60, "Emergency access accounts", "permanent, outside PIM", "safe"))
    d.append(_node("monitor", 40, 788, 280, 56, "Monitor and review", "", "info"))
    for y1, y2 in ((72, 98), (160, 226), (284, 310), (372, 398), (456, 482), (544, 570), (760, 786)):
        d.append(_marrow(s, "M180 " + str(y1) + "V" + str(y2)))
    d.append(_marrow(s, "M180 632V698", "dg-dashed"))
    d.append('</svg>')
    return "".join(d)


DIAGRAMS.update({
    "intune-windows-compliance-require-compliant-device": {
        "id": "intune-enrollment-compliance",
        "svg_mobile": intune_diagram_svg_mobile,
        "title": "Intune device enrollment and compliance flow",
        "lead": "Select a box (click, tap, or use Tab and Enter) to read what happens at each step from enrollment to access.",
        "svg": intune_diagram_svg,
        "nodes": INTUNE_NODES,
        "default": "evaluate",
        "source": ("Use compliance policies to set rules for devices you manage with Intune", "https://learn.microsoft.com/en-us/intune/intune-service/protect/device-compliance-get-started"),
    },
    "entra-phishing-resistant-mfa-passkeys": {
        "id": "phishing-resistant-mfa",
        "svg_mobile": prmfa_diagram_svg_mobile,
        "title": "Phishing-resistant MFA: methods, registration and enforcement",
        "lead": "Select a box (click, tap, or use Tab and Enter) to read how registration and Conditional Access work together.",
        "svg": prmfa_diagram_svg,
        "nodes": PRMFA_NODES,
        "default": "strength",
        "source": ("Authentication strengths overview", "https://learn.microsoft.com/en-us/entra/identity/authentication/concept-authentication-strengths"),
    },
    "entra-pim-admin-roles-just-in-time": {
        "id": "pim-break-glass",
        "svg_mobile": pim_diagram_svg_mobile,
        "title": "Privileged access: PIM just-in-time activation and emergency access",
        "lead": "Select a box (click, tap, or use Tab and Enter) to read how just-in-time admin access and emergency access accounts fit together.",
        "svg": pim_diagram_svg,
        "nodes": PIM_NODES,
        "default": "activate",
        "source": ("What is Microsoft Entra Privileged Identity Management?", "https://learn.microsoft.com/en-us/entra/id-governance/privileged-identity-management/pim-configure"),
    },
})
