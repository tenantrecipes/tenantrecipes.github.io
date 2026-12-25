"""UX Pack 4: technical level + implementation time badges, recipes overview (/recipes/),
Configuration Generator & Conditional Access Policy Builder, Security Configuration Checker,
Graph Permission Explorer, Azure Resource Naming Generator, JSON Diff, License & Capability Calculator,
and the Microsoft Roadmap & Deadlines Tracker (/roadmap/).

All interactive tools are 100 % client-side. JavaScript lives in external files under assets/ and all styling
in assets/style.css, so the strict CSP in tools/security_meta.py stays intact (no inline scripts, handlers or styles).
Reference data that must be verified (Graph permissions, CAF abbreviations, Azure naming rules) is embedded
from data/pack4/ or listed below with its Microsoft Learn source.
"""
import json
import pathlib
from html import escape as E

ROOT = pathlib.Path(__file__).resolve().parent
VERIFIED = "2026-12-24"


def esc(s):
    return E(str(s), quote=True)


def _inline(s):
    parts = str(s).split("`")
    return "".join(esc(p) if i % 2 == 0 else "<code>" + esc(p) + "</code>" for i, p in enumerate(parts))


# ------------------------------------------------------------------ 1. Level & implementation time
LEVELS = ("Beginner", "Intermediate", "Advanced")

# Editorial defaults per recipe. level = technical level, time = estimated hands-on implementation time
# (our planning estimate for a small or mid-size tenant, not a Microsoft figure).
RECIPE_META = {
    "agents-integrated-apps": ("Intermediate", "~30 min"),
    "agents-inventory-admin-center": ("Beginner", "~15 min"),
    "agents-restrict-blueprint-creation": ("Intermediate", "~30 min"),
    "autopilot-device-preparation-entra-join": ("Advanced", "~2 h"),
    "autopilot-register-hash-corporate-identifiers": ("Intermediate", "~45 min"),
    "autopilot-troubleshoot-enrollment": ("Intermediate", "~45 min"),
    "ca-block-legacy-auth": ("Beginner", "~20 min"),
    "ca-break-glass": ("Intermediate", "~45 min"),
    "ca-compliant-device-ai": ("Intermediate", "~30 min"),
    "ca-managed-risk-remediation-policy": ("Intermediate", "~30 min"),
    "ca-production-lockout-mistakes": ("Intermediate", "~30 min"),
    "ca-report-only-first": ("Beginner", "~20 min"),
    "ca-require-mfa-copilot": ("Beginner", "~20 min"),
    "ca-risk-based-ai": ("Intermediate", "~30 min"),
    "ca-sign-in-frequency-ai": ("Beginner", "~15 min"),
    "copilot-adoption-hub": ("Beginner", "~30 min"),
    "copilot-assign-license-graph": ("Intermediate", "~20 min"),
    "copilot-chat-pay-as-you-go": ("Beginner", "~20 min"),
    "copilot-pilot-group-licensing": ("Beginner", "~30 min"),
    "copilot-readiness-checklist": ("Beginner", "~45 min"),
    "copilot-studio-auth": ("Intermediate", "~20 min"),
    "copilot-studio-dlp": ("Intermediate", "~30 min"),
    "copilot-studio-environment-strategy": ("Intermediate", "~45 min"),
    "copilot-teams-meeting-transcription": ("Beginner", "~15 min"),
    "copilot-usage-graph": ("Intermediate", "~30 min"),
    "copilot-usage-report": ("Beginner", "~15 min"),
    "copilot-web-grounding-control": ("Beginner", "~15 min"),
    "defender-teams-zap-qr-phishing": ("Intermediate", "~30 min"),
    "entra-sms-voice-retirement-passkeys": ("Intermediate", "~1 h"),
    "entra-user-consent-restrict": ("Beginner", "~15 min"),
    "exchange-ews-cross-tenant-sharing-inventory": ("Intermediate", "~45 min"),
    "intune-app-protection-copilot": ("Intermediate", "~30 min"),
    "intune-compliance-baseline": ("Intermediate", "~45 min"),
    "intune-copilot-key-windows": ("Beginner", "~20 min"),
    "intune-deploy-m365-apps-channel": ("Beginner", "~30 min"),
    "intune-devices-stay-noncompliant": ("Intermediate", "~45 min"),
    "intune-edge-policies-ai": ("Beginner", "~20 min"),
    "intune-win32-install-test-windows-sandbox": ("Intermediate", "~45 min"),
    "intune-windows-autopatch": ("Intermediate", "~45 min"),
    "intune-windows-remote-lock-preview": ("Intermediate", "~30 min"),
    "license-inventory-script": ("Intermediate", "~20 min"),
    "mdi-rce-custom-detection-replacement": ("Advanced", "~1 h"),
    "mdo-recipient-conditions-or-audit": ("Intermediate", "~30 min"),
    "ntlm-signing-phase2-readiness": ("Advanced", "~1 h"),
    "pim-least-privilege-daily-ops": ("Advanced", "~2 h"),
    "prompt-1": ("Beginner", "~10 min"),
    "prompt-2": ("Beginner", "~10 min"),
    "prompt-3": ("Beginner", "~10 min"),
    "prompt-4": ("Beginner", "~10 min"),
    "purview-audit-copilot": ("Beginner", "~20 min"),
    "purview-dlp-copilot-location": ("Intermediate", "~30 min"),
    "purview-oversharing-assessment": ("Intermediate", "~45 min"),
    "purview-retention-copilot": ("Intermediate", "~30 min"),
    "purview-sensitivity-labels-copilot": ("Intermediate", "~45 min"),
    "sharepoint-otp-retirement-b2b": ("Intermediate", "~30 min"),
    "sharepoint-restricted-content-discovery": ("Beginner", "~20 min"),
    "sharepoint-restricted-search": ("Beginner", "~15 min"),
    "windows-refs-removable-media-audit": ("Intermediate", "~30 min"),
    "zero-trust-assessment-readonly": ("Intermediate", "~45 min"),
}

# Content-based fallback for recipes added later: level from step count and PowerShell/Graph/KQL usage.
_SCRIPT_HINTS = ("Connect-", "Get-Mg", "graph.microsoft.com", "PowerShell", "KQL", "Set-Mg", "New-Mg")


def _fallback_recipe(r):
    n = len(r.get("steps") or [])
    text = json.dumps(r, ensure_ascii=False)
    scripted = any(h in text for h in _SCRIPT_HINTS)
    if n <= 4 and not scripted:
        level = "Beginner"
    elif n >= 9 or (scripted and n >= 8):
        level = "Advanced"
    else:
        level = "Intermediate"
    mins = 15 if n <= 4 else 30 if n <= 6 else 45 if n <= 8 else 60
    return level, ("~" + str(mins) + " min" if mins < 60 else "~" + str(mins // 60) + " h")


def recipe_meta(r):
    """(level, implement_time). Explicit recipe fields win, then the editorial map, then the fallback."""
    lvl, t = RECIPE_META.get(r["id"]) or _fallback_recipe(r)
    lvl = r.get("level") or lvl
    t = r.get("implement_time") or t
    if lvl not in LEVELS:
        raise SystemExit("Recipe " + r["id"] + ": level must be one of " + str(LEVELS))
    return lvl, t


def guide_meta(g):
    """Guides: level from the content tier (pillar = Advanced, technical = Intermediate) unless LEVEL is set.
    Implementation time = sum of the guide's own phase time estimates, shown as the guide's phase span."""
    lvl = getattr(g, "LEVEL", None) or ("Advanced" if getattr(g, "TIER", "") == "pillar" else "Intermediate")
    t = getattr(g, "IMPLEMENT_TIME", None)
    if not t:
        n = len(getattr(g, "PHASES", []) or [])
        t = str(n) + " phases" if n else ""
    return lvl, t


def badges_html(level, impl, guide=False):
    cls = "lvl lvl-" + level.lower()
    out = '<li class="lvl-li"><span class="' + cls + '" title="Technical level (editorial estimate)">Level: ' + esc(level) + "</span></li>"
    if impl:
        label = "Implementation: " if not guide else "Scope: "
        title = "Estimated implementation time (editorial estimate)" if not guide else "Number of phases in this guide"
        out += '<li class="lvl-li"><span class="lvl lvl-time" title="' + title + '">' + label + esc(impl) + "</span></li>"
    return out


# Quick guides built outside the GUIDES list.
QUICK_GUIDE_META = {"guides/copilot-license-checks.html": ("Beginner", "5 checks")}


def enhance_levels(html_str, path, recipes, guides):
    """Insert level and implementation-time badges into the page header chips (recipes) or stats (guides)."""
    import re
    if 'class="lvl ' in html_str:
        return html_str
    m = re.match(r"^recipes/([a-z0-9-]+)\.html$", path)
    if m and m.group(1) in recipes:
        lvl, t = recipe_meta(recipes[m.group(1)])
        add = badges_html(lvl, t)
    elif path in QUICK_GUIDE_META:
        lvl, t = QUICK_GUIDE_META[path]
        add = ('<li class="lvl-li"><span class="lvl lvl-' + lvl.lower() + '" title="Technical level (editorial estimate)">Level: ' + esc(lvl) + '</span></li>'
               '<li class="lvl-li"><span class="lvl lvl-time" title="Scope of this quick guide">Scope: ' + esc(t) + '</span></li>')
    else:
        m = re.match(r"^guides/([a-z0-9-]+)\.html$", path)
        if not (m and m.group(1) in guides):
            return html_str
        lvl, t = guide_meta(guides[m.group(1)])
        add = badges_html(lvl, t, guide=True)
    mc = re.search(r'(<ul class="ph-chips">)(.*?)(</ul>)', html_str, re.S)
    if mc:
        return html_str[:mc.end(2)] + add + html_str[mc.end(2):]
    ms = re.search(r'(<dl class="hx-stats">)(.*?)(</dl>)', html_str, re.S)
    if ms:
        stat = '<div class="lvl-stat"><dt>Technical level</dt><dd><span class="lvl lvl-' + lvl.lower() + '">' + esc(lvl) + "</span></dd></div>"
        if t:
            stat += '<div class="lvl-stat"><dt>Scope</dt><dd>' + esc(t) + "</dd></div>"
        return html_str[:ms.end(2)] + stat + html_str[ms.end(2):]
    return html_str


# ------------------------------------------------------------------ 2. Recipes overview
RECIPES_PATH = "recipes/index.html"

# Editorial picks: core Microsoft 365 security baseline recipes (no popularity or view data).
ESSENTIAL = [
    ("ca-break-glass", "Emergency access accounts are the safety net for every Conditional Access change."),
    ("ca-report-only-first", "Test new Conditional Access policies in report-only mode before you enforce them."),
    ("ca-require-mfa-copilot", "Require multifactor authentication as a baseline for users."),
    ("ca-block-legacy-auth", "Block legacy authentication clients that can't do MFA."),
    ("pim-least-privilege-daily-ops", "Move privileged roles to just-in-time access with PIM."),
    ("intune-compliance-baseline", "Define device compliance before you require compliant devices."),
    ("entra-user-consent-restrict", "Stop users from consenting to risky apps."),
    ("purview-oversharing-assessment", "Find overshared content before a Copilot rollout."),
]


def _rdate(r):
    return r.get("updated") or r.get("created") or ""


def _recipe_card(rel, r, fmt_date, extra=""):
    lvl, t = recipe_meta(r)
    d = _rdate(r)
    return ('<article class="card p4-rc"><div class="fc-top"><div class="tag">' + esc(r["category"]) + "</div>"
            '<span class="lvl lvl-' + lvl.lower() + '">' + esc(lvl) + "</span></div>"
            '<h3><a href="' + rel + "recipes/" + r["id"] + '.html">' + esc(r["title"]) + "</a></h3>"
            + ("<p>" + esc(extra) + "</p>" if extra else "<p>" + esc(r.get("problem") or "") + "</p>")
            + '<p class="p4-rc-meta fine">' + ("Updated " + fmt_date(d) if d else "") + " · " + esc(t) + " implementation · "
            + str(len(r["steps"])) + " steps</p></article>")


def recipes_index_body(T, rel, R, fmt_date):
    ids = {r["id"]: r for r in R}
    recent = sorted(R, key=lambda r: (_rdate(r), r.get("created") or "", r["id"]), reverse=True)[:8]
    crumbs = [("Home", rel + "index.html"), ("Recipes", None)]
    hero = T.page_hero(rel, T.crumbs_dark(rel, RECIPES_PATH, crumbs), T.icon("layers") + "Recipes",
                       "Microsoft 365 admin recipes", "Short, concrete fixes for real Microsoft 365 admin problems. Start with the essential baseline recipes, or see what was updated most recently.", kind="page")
    ess = "".join(_recipe_card(rel, ids[i], fmt_date, why) for i, why in ESSENTIAL if i in ids)
    rec = "".join(_recipe_card(rel, r, fmt_date) for r in recent)
    cats = {}
    for r in R:
        cats.setdefault(r["category"], []).append(r)
    allr = ""
    for c in sorted(cats):
        allr += '<section class="p4-cat"><h3>' + esc(c) + ' <span class="fine">(' + str(len(cats[c])) + ')</span></h3><ul class="p4-all">'
        for r in sorted(cats[c], key=lambda x: x["title"].lower()):
            lvl, t = recipe_meta(r)
            allr += ('<li><a href="' + rel + "recipes/" + r["id"] + '.html">' + esc(r["title"]) + '</a> '
                     '<span class="lvl lvl-' + lvl.lower() + '">' + esc(lvl) + '</span> <span class="fine">' + esc(t) + "</span></li>")
        allr += "</ul></section>"
    return (hero + '<main class="wrap pg"><article class="doc p4-recipes">'
            '<section class="p4-sec" id="essential" aria-labelledby="ess-h"><h2 id="ess-h">Recommended / essential recipes</h2>'
            '<p>Editorial picks: the core Microsoft 365 security baseline recipes we recommend every tenant reviews first. These are our recommendations, not popularity rankings.</p>'
            '<div class="grid p4-grid">' + ess + "</div></section>"
            '<section class="p4-sec" id="recently-updated" aria-labelledby="ru-h"><h2 id="ru-h">Recently updated</h2>'
            '<p>The eight recipes with the most recent update date in our content data.</p>'
            '<div class="grid p4-grid">' + rec + "</div></section>"
            '<section class="p4-sec" id="all-recipes" aria-labelledby="all-h"><h2 id="all-h">All recipes by category</h2>'
            '<p class="fine">Level and implementation time are editorial estimates. Filter by topic in <a href="' + rel + 'index.html#library">the recipe library on the home page</a>.</p>'
            + allr + "</article></main>")


# ------------------------------------------------------------------ Client-side tools
CG_PATH = "tools/config-generator.html"
SC_PATH = "tools/security-checker.html"
GP_PATH = "tools/graph-permissions.html"
AN_PATH = "tools/azure-naming.html"
JD_PATH = "tools/json-diff.html"
LC_PATH = "tools/license-calculator.html"
RM_PATH = "roadmap/index.html"

TOOLS4 = [
    (CG_PATH, "Conditional Access", "Configuration Generator &amp; CA Policy Builder",
     "Enter tenant, policy name, targets and break-glass exclusion and get a Conditional Access policy as Graph JSON, YAML or PowerShell. Runs 100% locally.", "Open the generator"),
    (SC_PATH, "Microsoft 365 security", "Security Configuration Checker",
     "Interactive checklist across baseline, Entra ID, Conditional Access, PIM and authentication methods, with a readiness score and Markdown/JSON export.", "Start the checker"),
    (GP_PATH, "Microsoft Graph", "Microsoft Graph Permission Explorer",
     "Search and filter verified Microsoft Graph permissions by type, admin consent and workload, with least-privilege guidance.", "Explore permissions"),
    (AN_PATH, "Azure", "Azure Resource Naming Generator",
     "Generate Azure resource names with Cloud Adoption Framework abbreviations and check them against Azure naming rules.", "Generate names"),
    (JD_PATH, "Microsoft 365 admin", "JSON Comparison / Diff Tool",
     "Compare two JSON documents such as Conditional Access or Intune policy exports: added, removed and changed paths.", "Compare JSON"),
    (LC_PATH, "Licensing", "Microsoft 365 License &amp; Capability Calculator",
     "Estimate monthly and annual license cost with your own editable seat prices, and compare which security capabilities each plan includes.", "Open the calculator"),
]

L = "https://learn.microsoft.com/en-us/"
TOOL_SOURCES = {
    CG_PATH: [
        ("conditionalAccessPolicy resource type (Microsoft Graph v1.0)", L + "graph/api/resources/conditionalaccesspolicy?view=graph-rest-1.0"),
        ("Create conditionalAccessPolicy (Microsoft Graph v1.0)", L + "graph/api/conditionalaccessroot-post-policies?view=graph-rest-1.0"),
        ("New-MgIdentityConditionalAccessPolicy (Microsoft Graph PowerShell)", L + "powershell/module/microsoft.graph.identity.signins/new-mgidentityconditionalaccesspolicy"),
        ("conditionalAccessGrantControls resource type", L + "graph/api/resources/conditionalaccessgrantcontrols?view=graph-rest-1.0"),
        ("Require phishing-resistant multifactor authentication for administrators", L + "entra/identity/conditional-access/policy-admin-phish-resistant-mfa"),
        ("Manage emergency access accounts in Microsoft Entra ID", L + "entra/identity/role-based-access-control/security-emergency-access"),
        ("Plan a Conditional Access deployment", L + "entra/identity/conditional-access/plan-conditional-access"),
    ],
    SC_PATH: [
        ("Manage emergency access accounts in Microsoft Entra ID", L + "entra/identity/role-based-access-control/security-emergency-access"),
        ("Plan a Conditional Access deployment", L + "entra/identity/conditional-access/plan-conditional-access"),
        ("Plan a Privileged Identity Management deployment", L + "entra/id-governance/privileged-identity-management/pim-deployment-plan"),
        ("Authentication methods in Microsoft Entra ID", L + "entra/identity/authentication/concept-authentication-methods"),
        ("Microsoft Entra security defaults", L + "entra/fundamentals/security-defaults"),
    ],
    GP_PATH: [
        ("Microsoft Graph permissions reference", L + "graph/permissions-reference"),
        ("Overview of Microsoft Graph permissions", L + "graph/permissions-overview"),
    ],
    AN_PATH: [
        ("Abbreviation recommendations for Azure resources (Cloud Adoption Framework)", L + "azure/cloud-adoption-framework/ready/azure-best-practices/resource-abbreviations"),
        ("Define your naming convention (Cloud Adoption Framework)", L + "azure/cloud-adoption-framework/ready/azure-best-practices/resource-naming"),
        ("Naming rules and restrictions for Azure resources", L + "azure/azure-resource-manager/management/resource-name-rules"),
    ],
    JD_PATH: [
        ("RFC 8259: The JavaScript Object Notation (JSON) Data Interchange Format", "https://www.rfc-editor.org/rfc/rfc8259.html"),
        ("conditionalAccessPolicy resource type (Microsoft Graph v1.0)", L + "graph/api/resources/conditionalaccesspolicy?view=graph-rest-1.0"),
    ],
    LC_PATH: [
        ("Microsoft 365 and Office 365 platform service description (plan feature table)", L + "office365/servicedescriptions/office-365-platform-service-description/office-365-platform-service-description"),
        ("Microsoft Entra licensing", L + "entra/fundamentals/licensing"),
        ("Microsoft Defender service description", L + "office365/servicedescriptions/microsoft-365-service-descriptions/microsoft-365-tenantlevel-services-licensing-guidance/microsoft-defender-service-description"),
        ("Microsoft Purview service description", L + "office365/servicedescriptions/microsoft-365-service-descriptions/microsoft-365-tenantlevel-services-licensing-guidance/microsoft-purview-service-description"),
        ("Microsoft Entra ID Protection license requirements", L + "entra/id-protection/overview-identity-protection"),
    ],
}

PRIVACY = ('<aside class="co co-info tl-privacy" id="privacy"><p class="co-h">&#128274; Runs 100% locally in your browser — nothing leaves your device</p>'
           '<p>Everything you type or paste is processed by JavaScript on this page only. Nothing is uploaded or stored on a server. '
           'The page makes no network requests for your input.</p></aside>')


def _dates(fmt_date):
    return ('<p class="pd"><span><b>Published</b> <time datetime="' + VERIFIED + '">' + fmt_date(VERIFIED) + '</time></span>'
            '<span><b>Last verified</b> <time datetime="' + VERIFIED + '">' + fmt_date(VERIFIED) + '</time></span><a href="#sources">Sources</a></p>')


def _sources(path):
    return '<section class="st" id="sources"><h2>Sources</h2><ul class="st-l">' + "".join(
        '<li><a href="' + u + '">' + esc(t) + "</a></li>" for t, u in TOOL_SOURCES[path]) + "</ul></section>"


def _others(rel, here):
    items = [(p, t, d) for p, _, t, d, _ in TOOLS4] + [
        ("tools/json-formatter.html", "JSON Formatter &amp; Validator", "Format, minify, validate and sort keys."),
        ("tools/powershell-builder.html", "PowerShell &amp; Graph Snippet Builder", "Build ready-to-review Microsoft Graph PowerShell scripts."),
        ("code/ca-policy-generator.html", "Conditional Access policy generator (Code)", "Scenario-based Graph JSON and PowerShell for common CA policies."),
        ("tools/m365-self-assessment/", "Microsoft 365 security self-assessment", "31 yes/no questions with a score per area."),
    ]
    return ('<section class="ap-promo" aria-labelledby="p4-more-h"><p class="sec-k" id="p4-more-h">More tools · run in your browser</p><div class="ap-pg">'
            + "".join('<a class="ap-pc" href="' + rel + p + '"><strong>' + t + '</strong><span>' + d + "</span></a>" for p, t, d in items if p != here)
            + "</div></section>")


def _shell(T, rel, path, kicker, title, lead, inner, scripts, fmt_date, signup):
    crumbs = [("Home", rel + "index.html"), ("Tools", rel + "tools/index.html"), (title, None)]
    hero = T.page_hero(rel, T.crumbs_dark(rel, path, crumbs), T.icon("shield") + kicker, title, lead, kind="page")
    js = "".join('<script src="' + rel + "assets/" + s + '" defer></script>' for s in scripts)
    return (hero + '<main class="wrap pg"><article class="doc ap p3-tool p4-tool">' + _dates(fmt_date) + PRIVACY + inner
            + _sources(path) + _others(rel, path) + "</article>" + js + signup(rel, path.split("/")[-1][:-5]) + "</main>")


def _radio(name, value, label, checked=False):
    return '<label class="p3-check"><input type="radio" name="' + name + '" value="' + value + '"' + (" checked" if checked else "") + "> " + label + "</label>"


def config_body(T, rel, fmt_date, signup):
    inner = (
        '<aside class="co co-warn"><p class="co-h">Test safely</p><p>Create new policies in <b>Report-only</b> mode first, exclude your emergency access (break-glass) group, '
        'and check the sign-in logs before you switch a policy to On. Output is a starting point to review, not a deployment.</p></aside>'
        '<div class="p3-examples" role="group" aria-label="Presets"><span class="p3-lbl">Presets:</span>'
        '<button type="button" class="btn" data-cg-preset="mfa-all">Require MFA for all users</button>'
        '<button type="button" class="btn" data-cg-preset="block-legacy">Block legacy authentication</button>'
        '<button type="button" class="btn" data-cg-preset="compliant-admins">Require compliant device for admins</button>'
        '<button type="button" class="btn" data-cg-preset="phish-admins">Require phishing-resistant MFA for admins</button></div>'
        '<div class="p3-builder p4-builder">'
        '<form class="ap-form p3-form p4-form" id="cg-form" autocomplete="off">'
        '<div class="ap-f"><label for="cg-tenant">Tenant ID or domain <span class="fine">(optional, used in comments and Connect-MgGraph)</span></label>'
        '<input id="cg-tenant" type="text" spellcheck="false" placeholder="contoso.onmicrosoft.com or tenant GUID"></div>'
        '<div class="ap-f"><label for="cg-name">Policy name</label><input id="cg-name" type="text" maxlength="256" spellcheck="false" value="CA001: Require MFA for all users"></div>'
        '<fieldset class="p4-fs"><legend>Target users</legend>'
        + _radio("cg-target", "all", "All users", True) + _radio("cg-target", "admins", "Administrator roles (14 roles)")
        + _radio("cg-target", "group", "Specific groups") + _radio("cg-target", "users", "Specific users")
        + '<label for="cg-groups">Target group object IDs</label><input id="cg-groups" type="text" spellcheck="false" placeholder="GUID, comma separated" disabled>'
        '<label for="cg-users">Target user object IDs</label><input id="cg-users" type="text" spellcheck="false" placeholder="GUID, comma separated" disabled></fieldset>'
        '<fieldset class="p4-fs"><legend>Exclusions</legend>'
        '<label class="p3-check"><input type="checkbox" id="cg-bg-on" checked> Exclude break-glass group</label>'
        '<label for="cg-bg">Break-glass (emergency access) group object ID</label><input id="cg-bg" type="text" spellcheck="false" placeholder="Group object ID (GUID)">'
        '<label for="cg-excl">Other excluded group object IDs <span class="fine">(optional)</span></label><input id="cg-excl" type="text" spellcheck="false" placeholder="GUID, comma separated"></fieldset>'
        '<fieldset class="p4-fs"><legend>Grant control</legend>'
        + _radio("cg-grant", "mfa", "Require multifactor authentication (authentication strength)", True)
        + _radio("cg-grant", "mfa-builtin", "Require multifactor authentication (built-in control)")
        + _radio("cg-grant", "passwordless", "Require passwordless MFA strength")
        + _radio("cg-grant", "phish", "Require phishing-resistant MFA strength")
        + _radio("cg-grant", "compliant", "Require compliant device")
        + _radio("cg-grant", "block", "Block access")
        + '<label class="p3-check"><input type="checkbox" id="cg-hybrid" disabled> Also accept Microsoft Entra hybrid joined devices</label></fieldset>'
        '<fieldset class="p4-fs"><legend>Conditions</legend>'
        '<label class="p3-check"><input type="checkbox" id="cg-legacy"> Only legacy authentication clients (Exchange ActiveSync and other clients)</label>'
        + _radio("cg-loc", "any", "Any location", True)
        + _radio("cg-loc", "only-untrusted", "All locations except trusted locations")
        + _radio("cg-loc", "named", "Only specific named locations")
        + '<label for="cg-named">Named location IDs</label><input id="cg-named" type="text" spellcheck="false" placeholder="Named location GUID, comma separated" disabled>'
        '<label for="cg-freq">Sign-in frequency <span class="fine">(optional session control)</span></label>'
        '<select id="cg-freq"><option value="">No session control</option><option value="hours">Every time... use 1 hour</option><option value="days">Periodic reauthentication</option></select></fieldset>'
        '<fieldset class="p4-fs"><legend>Policy state</legend>'
        + _radio("cg-state", "enabledForReportingButNotEnforced", "Report-only (recommended)", True)
        + _radio("cg-state", "disabled", "Off") + _radio("cg-state", "enabled", "On (enforced)") + "</fieldset>"
        "</form>"
        '<div class="p3-result"><div class="code-tabs p4-tabs" role="tablist" aria-label="Output format">'
        '<button type="button" class="cs-tab" role="tab" id="cg-t-json" aria-controls="cg-panel" aria-selected="true" data-cg-fmt="json">JSON</button>'
        '<button type="button" class="cs-tab" role="tab" id="cg-t-yaml" aria-controls="cg-panel" aria-selected="false" tabindex="-1" data-cg-fmt="yaml">YAML</button>'
        '<button type="button" class="cs-tab" role="tab" id="cg-t-ps" aria-controls="cg-panel" aria-selected="false" tabindex="-1" data-cg-fmt="ps">PowerShell</button></div>'
        '<div class="p3-reshead"><h2 id="cg-out-h">Generated configuration</h2>'
        '<div class="p3-bar"><button type="button" class="btn p" id="cg-copy">Copy</button>'
        '<button type="button" class="btn" id="cg-download">Download</button></div></div>'
        '<p class="fine"><code id="cg-request">POST https://graph.microsoft.com/v1.0/identity/conditionalAccess/policies</code></p>'
        '<div role="tabpanel" id="cg-panel" aria-labelledby="cg-t-json"><pre class="cb" id="cg-out" data-lang-label="JSON" aria-labelledby="cg-out-h"><code id="cg-code"></code></pre></div>'
        '<p class="p3-status" id="cg-status" role="status" aria-live="polite"></p>'
        '<ul class="p4-msgs" id="cg-msgs"></ul></div></div>'
        '<section class="ap-how"><h2 id="how-it-works">How it works</h2><ul>'
        '<li><b>JSON</b> is the request body for <code>POST /v1.0/identity/conditionalAccess/policies</code>. <b>YAML</b> shows the same properties as a readable declarative spec. <b>PowerShell</b> builds a <code>$params</code> hashtable for <code>New-MgIdentityConditionalAccessPolicy -BodyParameter</code> and runs it with <code>-WhatIf</code> first.</li>'
        '<li>Built-in authentication strength IDs: multifactor authentication <code>00000000-0000-0000-0000-000000000002</code>, passwordless MFA <code>...0003</code>, phishing-resistant MFA <code>...0004</code>.</li>'
        '<li>Object IDs are validated as GUIDs. Replace every placeholder before you create the policy.</li>'
        '<li>Looking for scenario presets with risk policies and device code flow? See the <a href="' + rel + 'code/ca-policy-generator.html">Conditional Access policy generator</a> in the Code library.</li>'
        "</ul></section>")
    # fix the odd session option labels
    inner = inner.replace('<option value="hours">Every time... use 1 hour</option><option value="days">Periodic reauthentication</option>',
                          '<option value="hours">Every hour</option><option value="days">Every day</option>')
    return _shell(T, rel, CG_PATH, "Interactive tool · Conditional Access", "Configuration Generator &amp; CA Policy Builder",
                  "Build a Microsoft Entra Conditional Access policy from a form: tenant, policy name, targets, break-glass exclusion, grant controls, locations and state. Get ready-to-review JSON, YAML or PowerShell. Runs entirely in your browser.",
                  inner, ["pack4-common.js", "config-generator.js"], fmt_date, signup)


# Security Configuration Checker controls: (id, control, priority, link path, link label)
SC_DOMAINS = [
    ("baseline", "Microsoft 365 Security Baseline", [
        ("bl-ss", "Microsoft Secure Score is reviewed regularly and important actions are tracked", "medium", "tools/m365-self-assessment/", "M365 security self-assessment"),
        ("bl-audit", "Unified audit logging is turned on", "high", "guides/microsoft-365-audit-log-incident-ready.html", "Audit log readiness guide"),
        ("bl-admins", "Fewer than five Global Administrators, and admin roles are assigned only where needed", "high", "recipes/pim-least-privilege-daily-ops.html", "PIM least privilege recipe"),
        ("bl-mail", "Email authentication (SPF, DKIM, DMARC) is configured for every sending domain", "high", "guides/m365-email-authentication-spf-dkim-dmarc.html", "SPF, DKIM, DMARC guide"),
        ("bl-forward", "Automatic external email forwarding is blocked", "high", "guides/exchange-online-outbound-spam-auto-forwarding.html", "Outbound spam and forwarding guide"),
        ("bl-consent", "Users can't consent to apps freely; admin consent workflow is configured", "high", "recipes/entra-user-consent-restrict.html", "Restrict user consent recipe"),
        ("bl-defaults", "If no Conditional Access is used, security defaults are enabled", "medium", "guides/conditional-access-baseline-report-only-to-enforced.html", "Conditional Access baseline guide"),
    ]),
    ("identity", "Entra ID & Identity Hygiene", [
        ("id-stale", "Stale and inactive user accounts are reviewed and disabled", "medium", "recipes/license-inventory-script.html", "License inventory recipe"),
        ("id-guests", "Guest access and cross-tenant settings are restricted to what is needed", "high", "guides/entra-guest-access-cross-tenant-settings.html", "Guest access guide"),
        ("id-sync", "Microsoft Entra Connect / Cloud Sync servers and accounts are hardened", "high", "guides/entra-connect-sync-hardening.html", "Connect sync hardening guide"),
        ("id-apps", "App registrations and service principals with high privileges or secrets are reviewed", "high", "guides/entra-app-consent-governance.html", "App consent governance guide"),
        ("id-risk", "Sign-in and user risk are monitored (Microsoft Entra ID Protection, requires P2)", "medium", "recipes/ca-risk-based-ai.html", "Risk-based Conditional Access recipe"),
        ("id-signin", "Sign-in logs and audit logs are retained or exported for investigations", "medium", "guides/microsoft-365-audit-log-incident-ready.html", "Audit log readiness guide"),
    ]),
    ("ca", "Conditional Access", [
        ("ca-mfa", "A policy requires multifactor authentication for all users", "critical", "recipes/ca-require-mfa-copilot.html", "Require MFA recipe"),
        ("ca-legacy", "Legacy authentication is blocked", "critical", "recipes/ca-block-legacy-auth.html", "Block legacy authentication recipe"),
        ("ca-admin", "Administrators are required to use phishing-resistant MFA", "critical", "guides/entra-phishing-resistant-mfa-passkeys.html", "Phishing-resistant MFA guide"),
        ("ca-ro", "New or changed policies are tested in report-only mode first", "high", "recipes/ca-report-only-first.html", "Report-only first recipe"),
        ("ca-bg", "Every enforced policy excludes the emergency access group", "critical", "recipes/ca-break-glass.html", "Break-glass recipe"),
        ("ca-device", "Access to sensitive resources requires a compliant or hybrid joined device where appropriate", "medium", "guides/intune-windows-compliance-require-compliant-device.html", "Intune compliance guide"),
        ("ca-dcf", "Device code flow is blocked or limited to documented exceptions", "high", "guides/conditional-access-baseline-report-only-to-enforced.html", "Conditional Access baseline guide"),
    ]),
    ("pim", "Privileged Access (PIM & Break-Glass)", [
        ("pim-bg", "Two cloud-only emergency access accounts exist with permanent Global Administrator and phishing-resistant methods", "critical", "recipes/ca-break-glass.html", "Break-glass recipe"),
        ("pim-alert", "Sign-ins by emergency access accounts trigger an alert, and the accounts are tested regularly", "high", "code/kql-break-glass-signin-alert.html", "Break-glass sign-in alert (KQL)"),
        ("pim-eligible", "Privileged roles are assigned as eligible in PIM instead of permanently active", "high", "guides/entra-pim-admin-roles-just-in-time.html", "PIM guide"),
        ("pim-activate", "Activation of high-impact roles requires MFA or an authentication context, justification and approval", "high", "recipes/pim-least-privilege-daily-ops.html", "PIM least privilege recipe"),
        ("pim-approvers", "At least two approvers are configured for roles that require approval", "medium", "recipes/pim-least-privilege-daily-ops.html", "PIM least privilege recipe"),
        ("pim-review", "Privileged access is reviewed regularly and PIM audit history is monitored", "medium", "guides/entra-pim-admin-roles-just-in-time.html", "PIM guide"),
    ]),
    ("auth", "Authentication Methods", [
        ("am-policy", "The Authentication methods policy enables phishing-resistant methods for admins and targeted users", "high", "guides/entra-phishing-resistant-mfa-passkeys.html", "Phishing-resistant MFA guide"),
        ("am-weak", "SMS and voice call methods are being phased out in favour of stronger methods", "high", "recipes/entra-sms-voice-retirement-passkeys.html", "SMS/voice retirement recipe"),
        ("am-reg", "MFA registration is monitored and users without strong methods are followed up", "medium", "tools/powershell-builder.html", "PowerShell builder (MFA registration)"),
        ("am-tap", "Temporary Access Pass is available to bootstrap passwordless registration", "medium", "guides/entra-phishing-resistant-mfa-passkeys.html", "Phishing-resistant MFA guide"),
        ("am-sspr", "Self-service password reset uses strong methods and is limited to the right users", "medium", "guides/entra-phishing-resistant-mfa-passkeys.html", "Phishing-resistant MFA guide"),
    ]),
]


def checker_body(T, rel, fmt_date, signup):
    dom_cards = ""
    sections = ""
    n = 0
    for did, dname, ctrls in SC_DOMAINS:
        dom_cards += ('<div class="sc-dom"><div class="sc-dom-h"><span>' + esc(dname) + '</span><span class="fine" id="sc-dom-' + did + '"></span></div>'
                      '<progress class="p4-progress" id="sc-bar-' + did + '" max="100" value="0" aria-label="' + esc(dname) + ' progress"></progress></div>')
        rows = ""
        for cid, text, prio, link, label in ctrls:
            n += 1
            btns = "".join('<button type="button" class="sc-btn sc-' + k + '" data-sc-set="' + k + '" aria-pressed="false">' + lab + "</button>"
                           for k, lab in (("pass", "Pass"), ("progress", "In progress"), ("gap", "Gap"), ("na", "N/A")))
            rows += ('<li class="sc-item" data-sc-control="' + cid + '" data-sc-domain="' + did + '" data-sc-priority="' + prio + '" data-sc-status="open">'
                     '<div class="sc-main"><span class="sc-title">' + esc(text) + '</span>'
                     '<div class="sc-meta"><span class="p4-prio p4-prio-' + prio + '">' + prio.capitalize() + '</span>'
                     '<span class="sc-link fine"><a href="' + rel + link + '">' + esc(label) + "</a></span></div></div>"
                     '<div class="sc-btns" role="group" aria-label="Status for: ' + esc(text) + '">' + btns + "</div></li>")
        sections += ('<section class="p3-sec sc-section" data-sc-domain-section="' + did + '" aria-labelledby="sc-h-' + did + '"><h2 id="sc-h-' + did + '">' + esc(dname) + '</h2>'
                     '<ol class="sc-list">' + rows + "</ol></section>")
    inner = (
        '<aside class="co co-info"><p class="co-h">Self-assessment, not an audit</p><p>Record your own assessment of each control. Answers are saved only in this browser. '
        'For a broader questionnaire across identity, devices, email, data and logging, use the <a href="' + rel + 'tools/m365-self-assessment/">Microsoft 365 security self-assessment</a>. '
        'For a scan of your domain\'s public DNS and email records, use the <a href="' + rel + 'tools/security-check/">Domain &amp; Microsoft 365 security check</a>.</p></aside>'
        '<div id="sc-app">'
        '<section class="sc-dash" aria-labelledby="sc-score-h"><div class="sc-score-box"><p class="cs-k" id="sc-score-h">Readiness score</p>'
        '<p class="sc-score" id="sc-score">0%</p><progress class="p4-progress sc-total" id="sc-meter" max="100" value="0" aria-labelledby="sc-score-h"></progress>'
        '<p class="fine" id="sc-summary"></p><p class="fine" id="sc-assessed"></p>'
        '<p class="fine">Weighted: Critical = 3, High = 2, Medium = 1. Pass = full weight, In progress = half, Gap and not assessed = 0. N/A is excluded.</p></div>'
        '<div class="sc-doms">' + dom_cards + "</div></section>"
        '<div class="p3-bar"><button type="button" class="btn p" id="sc-md">Export to Markdown</button>'
        '<button type="button" class="btn" id="sc-json">Export to JSON</button>'
        '<button type="button" class="btn" id="sc-reset">Reset</button></div>'
        '<p class="p3-status" id="sc-status" role="status" aria-live="polite"></p>'
        + sections +
        '<section class="p3-sec" aria-labelledby="sc-act-h"><h2 id="sc-act-h">Prioritised actions</h2><ol class="sc-actions" id="sc-actions"></ol></section>'
        "</div>")
    return _shell(T, rel, SC_PATH, "Interactive tool · Microsoft 365 security", "Security Configuration Checker",
                  "Check " + str(n) + " core controls across the Microsoft 365 security baseline, Entra ID identity hygiene, Conditional Access, privileged access (PIM and break-glass) and authentication methods. Get a live readiness score and export to Markdown or JSON. Runs entirely in your browser.",
                  inner, ["pack4-common.js", "security-checker.js"], fmt_date, signup)


def graph_body(T, rel, fmt_date, signup):
    data = json.loads((ROOT / "data" / "pack4" / "graph-permissions.json").read_text(encoding="utf-8"))
    perms = data["permissions"]
    workloads = sorted({w for p in perms for w in p["workloads"]})
    wl_label = {"Users": "Users & identity", "Groups": "Groups", "Devices": "Devices", "Intune": "Intune", "Conditional Access": "Conditional Access",
                "Audit": "Audit, reports & security", "Mail": "Mail", "Sites": "Sites & files"}
    opts = "".join('<option value="' + esc(w) + '">' + esc(wl_label.get(w, w)) + "</option>" for w in workloads)
    inner = (
        '<p>Catalog of ' + str(len(perms)) + ' Microsoft Graph permissions commonly used by Microsoft 365 administrators. Names, permission types, permission IDs and admin consent requirements are taken from the '
        '<a href="' + L + 'graph/permissions-reference">Microsoft Graph permissions reference</a>. The guidance column is our own least-privilege advice.</p>'
        '<form class="p4-filters" id="gp-form" autocomplete="off">'
        '<div class="ap-f"><label for="gp-q">Search</label><input id="gp-q" type="search" placeholder="e.g. Policy.Read, audit, BitLocker"></div>'
        '<div class="ap-f"><label for="gp-type">Permission type</label><select id="gp-type"><option value="">Delegated and application</option><option value="delegated">Delegated</option><option value="application">Application</option></select></div>'
        '<div class="ap-f"><label for="gp-workload">Workload</label><select id="gp-workload"><option value="">All workloads</option>' + opts + "</select></div>"
        '<div class="ap-f"><label for="gp-admin">Admin consent</label><select id="gp-admin"><option value="">Any</option><option value="yes">Admin consent required</option><option value="delegated-no">Delegated without admin consent</option></select></div>'
        '<button type="button" class="btn" id="gp-reset">Reset filters</button></form>'
        '<div class="p3-bar"><p class="p3-status" id="gp-count" role="status" aria-live="polite"></p><button type="button" class="btn" id="gp-copy-list">Copy shown permission names</button></div>'
        '<p class="p3-status" id="gp-status" role="status" aria-live="polite"></p>'
        '<div class="p3-tablewrap"><table class="p3-table p4-gp"><thead><tr><th scope="col">Permission</th><th scope="col">Delegated</th><th scope="col">Application</th><th scope="col">Least-privilege guidance</th></tr></thead>'
        '<tbody id="gp-rows"></tbody></table></div>'
        '<noscript><p>Enable JavaScript to search and filter. The full catalog is listed below.</p><ul>'
        + "".join("<li><code>" + esc(p["name"]) + "</code></li>" for p in perms) + "</ul></noscript>"
        '<section class="ap-how"><h2 id="how-it-works">Delegated vs application</h2><ul>'
        '<li><b>Delegated</b> permissions are used when a signed-in user is present. The app can never do more than the signed-in user is allowed to do.</li>'
        '<li><b>Application</b> permissions are used by daemons and background services without a signed-in user, and usually grant tenant-wide access. Always require admin consent.</li>'
        '<li>Prefer the least-privileged permission that works, and review granted permissions regularly.</li></ul></section>'
        '<script type="application/json" id="gp-data">' + json.dumps({"permissions": perms}, ensure_ascii=False).replace("</", "<\\/") + "</script>")
    return _shell(T, rel, GP_PATH, "Interactive tool · Microsoft Graph", "Microsoft Graph Permission Explorer",
                  "Search and filter " + str(len(perms)) + " verified Microsoft Graph permissions by delegated or application type, admin consent and workload, with permission IDs, least-privilege guidance and one-click copy. Works offline in your browser.",
                  inner, ["pack4-common.js", "graph-permissions.js"], fmt_date, signup)


# Azure resource types: CAF abbreviation + naming rules from "Naming rules and restrictions for Azure resources".
# (abbr, name, provider, min, max, regex, allowed text, scope, instance suffix, upper allowed)
AZ_TYPES = [
    ("rg", "Resource group", "Microsoft.Resources/resourceGroups", 1, 90, r"^[\w.()-]+$", "letters, digits, underscores, hyphens, periods, parentheses", "subscription", False, True),
    ("kv", "Key vault", "Microsoft.KeyVault/vaults", 3, 24, r"^[A-Za-z][A-Za-z0-9-]*[A-Za-z0-9]$", "letters, digits, hyphens; start with a letter; end with letter or digit; no consecutive hyphens", "global", True, True),
    ("st", "Storage account", "Microsoft.Storage/storageAccounts", 3, 24, r"^[a-z0-9]+$", "lowercase letters and numbers only", "global", True, False),
    ("vnet", "Virtual network", "Microsoft.Network/virtualNetworks", 2, 64, r"^[A-Za-z0-9]([A-Za-z0-9._-]*[A-Za-z0-9_])?$", "letters, digits, underscores, periods, hyphens", "resource group", True, True),
    ("snet", "Subnet", "Microsoft.Network/virtualNetworks/subnets", 1, 80, r"^[A-Za-z0-9]([A-Za-z0-9._-]*[A-Za-z0-9_])?$", "letters, digits, underscores, periods, hyphens", "virtual network", True, True),
    ("nsg", "Network security group", "Microsoft.Network/networkSecurityGroups", 1, 80, r"^[A-Za-z0-9]([A-Za-z0-9._-]*[A-Za-z0-9_])?$", "letters, digits, underscores, periods, hyphens", "resource group", True, True),
    ("log", "Log Analytics workspace", "Microsoft.OperationalInsights/workspaces", 4, 63, r"^[A-Za-z0-9][A-Za-z0-9-]*[A-Za-z0-9]$", "letters, digits, hyphens; start and end with letter or digit", "resource group", True, True),
    ("appi", "Application Insights", "Microsoft.Insights/components", 1, 260, r"^[^%&\\?/]*[^%&\\?/. ]$", "can't use % & \\ ? / or end with space or period", "resource group", True, True),
    ("asp", "App Service plan", "Microsoft.Web/serverFarms", 1, 60, r"^[A-Za-z0-9-]+$", "letters, digits, hyphens", "resource group", False, True),
    ("app", "Web app", "Microsoft.Web/sites", 2, 60, r"^[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?$", "letters, digits, hyphens; can't start or end with hyphen", "global", True, True),
    ("func", "Function app", "Microsoft.Web/sites", 2, 60, r"^[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?$", "letters, digits, hyphens; can't start or end with hyphen", "global", True, True),
    ("sql", "SQL Database server", "Microsoft.Sql/servers", 1, 63, r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?$", "lowercase letters, digits, hyphens; can't start or end with hyphen", "global", True, False),
    ("sqldb", "SQL database", "Microsoft.Sql/servers/databases", 1, 128, r"^[^<>*%&:/\\?]*[^<>*%&:/\\?. ]$", "can't use < > * % & : / \\ ? or end with period or space", "server", False, True),
    ("vm", "Virtual machine (Windows)", "Microsoft.Compute/virtualMachines", 1, 15, r"^[A-Za-z0-9-]+$", "1–15 characters for Windows; no periods or underscores", "resource group", True, True),
    ("vm", "Virtual machine (Linux)", "Microsoft.Compute/virtualMachines", 1, 64, r"^[A-Za-z0-9._-]+$", "1–64 characters for Linux", "resource group", True, True),
    ("id", "Managed identity", "Microsoft.ManagedIdentity/userAssignedIdentities", 3, 128, r"^[A-Za-z0-9][A-Za-z0-9_-]*$", "letters, digits, hyphens, underscores; start with letter or digit", "resource group", True, True),
    ("pip", "Public IP address", "Microsoft.Network/publicIPAddresses", 1, 80, r"^[A-Za-z0-9]([A-Za-z0-9._-]*[A-Za-z0-9_])?$", "letters, digits, underscores, periods, hyphens", "resource group", True, True),
    ("cr", "Container registry", "Microsoft.ContainerRegistry/registries", 5, 50, r"^[A-Za-z0-9]+$", "letters and digits only", "global", True, True),
]

REGIONS = [
    ("", "No region in name"),
    ("swedencentral", "Sweden Central (swedencentral)"),
    ("westeurope", "West Europe (westeurope)"),
    ("northeurope", "North Europe (northeurope)"),
    ("germanywestcentral", "Germany West Central (germanywestcentral)"),
    ("uksouth", "UK South (uksouth)"),
    ("eastus", "East US (eastus)"),
    ("eastus2", "East US 2 (eastus2)"),
    ("westus", "West US (westus)"),
    ("swec", "Short code: swec (Sweden Central)"),
    ("weu", "Short code: weu (West Europe)"),
    ("neu", "Short code: neu (North Europe)"),
    ("eus", "Short code: eus (East US)"),
]


def azure_body(T, rel, fmt_date, signup):
    types = []
    for i, t in enumerate(AZ_TYPES):
        types.append({"key": str(i), "abbr": t[0], "name": t[1], "provider": t[2], "min": t[3], "max": t[4], "re": t[5],
                      "allowed": t[6], "scope": t[7], "instance": t[8], "upper": t[9], "noDoubleHyphen": t[0] == "kv"})
    boxes = "".join('<label class="p3-check"><input type="checkbox" data-an-type="' + t["key"] + '" checked> ' + esc(t["name"]) + " <code>" + esc(t["abbr"]) + "</code></label>"
                    for t in types)
    regions = "".join('<option value="' + v + '">' + esc(l) + "</option>" for v, l in REGIONS)
    inner = (
        '<form class="ap-form p3-form p4-form" id="an-form" autocomplete="off"><div class="p4-formgrid">'
        '<div class="ap-f"><label for="an-workload">Workload, application or project</label><input id="an-workload" type="text" value="payments" spellcheck="false"></div>'
        '<div class="ap-f"><label for="an-component">Component or role <span class="fine">(optional)</span></label><input id="an-component" type="text" spellcheck="false" placeholder="e.g. api, web"></div>'
        '<div class="ap-f"><label for="an-env">Environment</label><select id="an-env"><option value="prod">prod</option><option value="test">test</option><option value="dev">dev</option><option value="stage">stage</option><option value="qa">qa</option><option value="">(none)</option></select></div>'
        '<div class="ap-f"><label for="an-region">Region</label><select id="an-region">' + regions + "</select></div>"
        '<div class="ap-f"><label for="an-instance">Instance number</label><input id="an-instance" type="number" min="1" max="999" value="1"></div>'
        '</div><fieldset class="p4-fs"><legend>Resource types</legend><div class="p4-checks">' + boxes + '</div>'
        '<div class="p3-bar"><button type="button" class="btn" id="an-all">Select all</button><button type="button" class="btn" id="an-none">Select none</button></div></fieldset></form>'
        '<div class="p3-bar"><button type="button" class="btn p" id="an-copy-all">Copy all names</button><button type="button" class="btn" id="an-download">Download CSV</button></div>'
        '<p class="p3-status" id="an-status" role="status" aria-live="polite"></p>'
        '<div class="p3-tablewrap"><table class="p3-table"><thead><tr><th scope="col">Resource type</th><th scope="col">Name</th><th scope="col"><span class="sr">Copy</span></th><th scope="col">Rule check</th></tr></thead><tbody id="an-rows"></tbody></table></div>'
        '<section class="ap-how"><h2 id="how-it-works">Naming pattern</h2><ul>'
        '<li>Pattern: <code>&lt;abbreviation&gt;-&lt;workload&gt;-&lt;component&gt;-&lt;environment&gt;-&lt;region&gt;-&lt;instance&gt;</code>, following the Cloud Adoption Framework naming components. Empty parts are left out.</li>'
        '<li>Storage accounts and container registries can\'t contain hyphens, so their names are joined without separators and storage account names are lowercase.</li>'
        '<li>Abbreviations come from the CAF abbreviation list. CAF uses <code>log</code> for Log Analytics workspaces.</li>'
        '<li>CAF examples use region names such as <code>eastus2</code> or <code>westeu</code>. Short codes such as <code>swec</code>, <code>weu</code>, <code>neu</code> and <code>eus</code> are common conventions, not an official Microsoft standard.</li>'
        '<li>Windows virtual machine names are limited to 15 characters, so long workload names need shorter components.</li>'
        "</ul></section>"
        '<script type="application/json" id="an-data">' + json.dumps({"types": types}).replace("</", "<\\/") + "</script>")
    return _shell(T, rel, AN_PATH, "Interactive tool · Azure", "Azure Resource Naming Generator",
                  "Generate consistent Azure resource names with Cloud Adoption Framework abbreviations, workload, environment, region and instance number, validate each name against the Azure naming rules, and preview a whole workload at once.",
                  inner, ["pack4-common.js", "azure-naming.js"], fmt_date, signup)


def diff_body(T, rel, fmt_date, signup):
    inner = (
        '<div class="p3-grid">'
        '<div class="p3-col"><label for="jd-a">Document A (old / baseline)</label><textarea id="jd-a" class="p3-ta" spellcheck="false" rows="16" placeholder="Paste the first JSON document"></textarea></div>'
        '<div class="p3-col"><label for="jd-b">Document B (new / changed)</label><textarea id="jd-b" class="p3-ta" spellcheck="false" rows="16" placeholder="Paste the second JSON document"></textarea></div></div>'
        '<div class="p3-bar"><label for="jd-match">Match array items by key <span class="fine">(optional)</span></label>'
        '<input id="jd-match" type="text" class="p4-in" spellcheck="false" placeholder="e.g. id or displayName">'
        '<button type="button" class="btn p" id="jd-run">Compare</button>'
        '<button type="button" class="btn" id="jd-sample">Load sample CA policy diff</button>'
        '<button type="button" class="btn" id="jd-swap">Swap A and B</button>'
        '<button type="button" class="btn" id="jd-copy">Copy diff</button>'
        '<button type="button" class="btn" id="jd-download">Download diff (.json)</button>'
        '<button type="button" class="btn" id="jd-clear">Clear</button></div>'
        '<p class="p3-status" id="jd-status" role="status" aria-live="polite"></p>'
        '<p class="p4-summary" id="jd-summary"></p>'
        '<div class="p3-tablewrap"><table class="p3-table jd-table"><thead><tr><th scope="col">Change</th><th scope="col">Path</th><th scope="col">A (old)</th><th scope="col">B (new)</th></tr></thead><tbody id="jd-rows"></tbody></table></div>'
        '<details class="p4-norm"><summary>Normalized documents (keys sorted)</summary><div class="p3-grid">'
        '<div class="p3-col"><h3>A</h3><pre class="cb" data-lang-label="JSON"><code id="jd-norm-a"></code></pre></div>'
        '<div class="p3-col"><h3>B</h3><pre class="cb" data-lang-label="JSON"><code id="jd-norm-b"></code></pre></div></div></details>'
        '<section class="ap-how"><h2 id="how-it-works">How it works</h2><ul>'
        '<li>Both documents are parsed as strict JSON. Object key order is ignored, so reordered keys are not reported as changes.</li>'
        '<li><b>Added</b> = only in B, <b>Removed</b> = only in A, <b>Changed</b> = different value or type. Paths use dot and bracket notation, for example <code>conditions.users.excludeGroups[0]</code>.</li>'
        '<li>Arrays are compared position by position by default. Enter a key such as <code>id</code> to match array items that have that key, which helps when items were reordered.</li>'
        '<li>Graph exports contain read-only properties such as <code>id</code>, <code>createdDateTime</code> and <code>modifiedDateTime</code>; differences in those are expected between tenants.</li>'
        "</ul></section>")
    return _shell(T, rel, JD_PATH, "Interactive tool · Microsoft 365 admin", "JSON Comparison / Diff Tool",
                  "Compare two JSON documents, for example two Conditional Access or Intune policy exports. Key order is normalized and every added, removed or changed path is listed with old and new values. Runs entirely in your browser.",
                  inner, ["pack4-common.js", "json-diff.js"], fmt_date, signup)


# Capability matrix. Values verified against Microsoft service descriptions and licensing pages (see Sources).
# Columns: Business Basic, Business Standard, Business Premium, Microsoft 365 E3, Microsoft 365 E5,
#          Entra ID P1, Entra ID P2, Intune Plan 1, Microsoft 365 Copilot
LC_COLS = [("bb", "Business Basic"), ("bs", "Business Standard"), ("bp", "Business Premium"), ("e3", "Microsoft 365 E3"),
           ("e5", "Microsoft 365 E5"), ("p1", "Entra ID P1"), ("p2", "Entra ID P2"), ("i1", "Intune Plan 1"), ("cop", "Microsoft 365 Copilot")]
Y, N, A = "Included", "Not included", "Add-on"
LC_MATRIX = [
    ("Conditional Access", [N, N, Y, Y, Y, Y, Y, N, N], "Entra ID P1 is included in Business Premium, E3 and E5."),
    ("Risk-based Conditional Access (ID Protection)", [N, N, N, N, Y, N, Y, N, N], "Requires Entra ID P2, included in E5. Business Premium can add it with the Defender Suite add-on."),
    ("Privileged Identity Management (PIM)", [N, N, N, N, Y, N, Y, N, N], "Requires Entra ID P2 or Entra ID Governance."),
    ("Microsoft Intune", [N, N, Y, Y, Y, N, N, Y, N], "Platform service description: Intune is not in Business Basic/Standard."),
    ("Endpoint protection", [N, N, "Defender for Business", "Defender for Endpoint P1", "Defender for Endpoint P2", N, N, N, N], "Business Premium includes Microsoft Defender for Business."),
    ("Defender for Office 365", [N, N, "Plan 1", "Plan 1", "Plan 2", N, N, N, N], "Defender service description lists M365 E3 for Plan 1."),
    ("Manual sensitivity labels", [N, N, Y, Y, Y, N, N, N, N], "Automatic sensitivity labeling requires E5 or an Information Protection add-on."),
    ("DLP for Exchange, SharePoint and OneDrive", [N, N, Y, Y, Y, N, N, N, N], ""),
    ("Endpoint DLP", [N, N, N, N, Y, N, N, N, N], ""),
    ("Audit (Premium)", [N, N, N, N, Y, N, N, N, N], "Audit (Standard) is included in all listed Microsoft 365 plans."),
]
LC_PLANS = [
    ("bb", "Microsoft 365 Business Basic"), ("bs", "Microsoft 365 Business Standard"), ("bp", "Microsoft 365 Business Premium"),
    ("e3", "Microsoft 365 E3"), ("e5", "Microsoft 365 E5"), ("p1", "Microsoft Entra ID P1"), ("p2", "Microsoft Entra ID P2"),
    ("i1", "Microsoft Intune Plan 1"), ("cop", "Microsoft 365 Copilot"),
]


def _cell(v):
    cls = "lc-yes" if v == Y else "lc-no" if v == N else "lc-part"
    return cls, v


def license_body(T, rel, fmt_date, signup):
    rows = ""
    for pid, name in LC_PLANS:
        rows += ('<tr data-lc-plan="' + pid + '"><th scope="row" data-lc-name>' + esc(name) + '</th>'
                 '<td><input type="number" min="0" step="1" value="0" data-lc-seats aria-label="Seats for ' + esc(name) + '"></td>'
                 '<td><input type="number" min="0" step="0.01" value="" placeholder="enter price" data-lc-price aria-label="Estimated price per seat per month for ' + esc(name) + ', editable estimate"></td>'
                 '<td data-lc-monthly></td><td data-lc-annual></td></tr>')
    head = "".join('<th scope="col" data-col="' + c + '">' + esc(n) + "</th>" for c, n in LC_COLS)
    mrows = ""
    for feat, vals, note in LC_MATRIX:
        mrows += '<tr><th scope="row">' + esc(feat) + ("<div class=\"fine\">" + esc(note) + "</div>" if note else "") + "</th>"
        for (c, _), v in zip(LC_COLS, vals):
            cls, txt = _cell(v)
            mrows += '<td class="' + cls + '" data-col="' + c + '">' + esc(txt) + "</td>"
        mrows += "</tr>"
    hl = "".join('<label class="p3-check"><input type="checkbox" data-lc-col="' + c + '"> ' + esc(n) + "</label>" for c, n in LC_COLS)
    inner = (
        '<aside class="co co-warn"><p class="co-h">Editable estimates, not Microsoft quotes</p><p>Price fields start empty. Enter your own estimated or contracted price per seat per month in your currency. '
        'Prices vary by country, currency, agreement and billing term; check your Microsoft agreement or partner for actual prices.</p></aside>'
        '<div class="p3-bar"><label for="lc-currency">Currency label <span class="fine">(optional)</span></label><input id="lc-currency" type="text" class="p4-in" maxlength="8" placeholder="e.g. EUR, SEK, USD"></div>'
        '<div class="p3-tablewrap"><table class="p3-table lc-table" id="lc-plans"><thead><tr><th scope="col">Plan</th><th scope="col">Seats</th><th scope="col">Estimated price per seat / month (editable)</th><th scope="col">Monthly estimate</th><th scope="col">Annual estimate</th></tr></thead>'
        '<tbody>' + rows + '</tbody><tfoot><tr><th scope="row">Total</th><td id="lc-total-seats">0</td><td></td><td id="lc-total-monthly"></td><td id="lc-total-annual"></td></tr></tfoot></table></div>'
        '<div class="p3-bar"><button type="button" class="btn p" id="lc-csv">Export CSV</button><button type="button" class="btn" id="lc-reset">Reset</button></div>'
        '<p class="p3-status" id="lc-status" role="status" aria-live="polite"></p>'
        '<section class="p3-sec" aria-labelledby="lc-mx-h"><h2 id="lc-mx-h">Capability matrix</h2>'
        '<p>Which security capabilities each plan includes, based on Microsoft\'s service descriptions and licensing documentation (checked ' + VERIFIED + '). Add-on suites and country-specific offers can change what a tenant has.</p>'
        '<fieldset class="p4-fs"><legend>Highlight plans</legend><div class="p4-checks">' + hl + "</div></fieldset>"
        '<div class="p3-tablewrap"><table class="p3-table lc-matrix" id="lc-matrix"><thead><tr><th scope="col">Capability</th>' + head + "</tr></thead><tbody>" + mrows + "</tbody></table></div>"
        '<p class="fine">Microsoft 365 Copilot is an add-on that requires an eligible base license; it does not add the security capabilities listed here.</p></section>')
    return _shell(T, rel, LC_PATH, "Interactive tool · Licensing", "Microsoft 365 License &amp; Capability Calculator",
                  "Estimate monthly and annual Microsoft 365 license costs with your own editable seat prices, and compare which security capabilities Business Basic, Standard, Premium, E3, E5, Entra ID P1/P2, Intune Plan 1 and Copilot include.",
                  inner, ["pack4-common.js", "license-calculator.js"], fmt_date, signup)


# ------------------------------------------------------------------ 6. Roadmap & deadlines tracker
_DL_RE = None


def _kind(e, NW):
    global _DL_RE
    if _DL_RE is None:
        import re
        _DL_RE = re.compile(NW._DEADLINE_INCLUDE_RE.pattern, re.I)
    hay = e["title"] + " " + (e.get("effective_note") or "")
    kinds = []
    if e.get("category") == "Retirements":
        kinds.append("retirement")
    if _DL_RE.search(hay) and e.get("category") != "Security incidents":
        kinds.append("deadline")
    if not kinds:
        kinds.append("change")
    return kinds


def roadmap_items(NW):
    return sorted([e for e in NW.load_curated() if e.get("effective")], key=lambda e: (e["effective"], e["id"]))


def roadmap_body(T, rel, NW, fmt_date, today):
    items = roadmap_items(NW)
    dl_ids = {e["id"] for e in NW.deadline_items(today)}
    cats = sorted({e["category"] for e in items})
    opts = "".join('<option value="' + esc(c) + '">' + esc(c) + "</option>" for c in cats)
    groups = {}
    for e in items:
        groups.setdefault(e["effective"][:7], []).append(e)
    import datetime
    out = ""
    for ym in sorted(groups):
        y, m = ym.split("-")
        label = datetime.date(int(y), int(m), 1).strftime("%B %Y")
        lis = ""
        for e in groups[ym]:
            kinds = _kind(e, NW)
            past = e["effective"] < today
            prim = e.get("primary") or {}
            tags = '<span class="rm-tag">' + esc(e["category"]) + "</span>"
            if "retirement" in kinds:
                tags += '<span class="rm-tag rm-ret">Retirement</span>'
            if e["id"] in dl_ids:
                tags += '<span class="rm-tag rm-dl">In deadlines calendar</span>'
            lis += ('<li class="rm-item' + (" rm-is-past" if past else "") + '" data-rm-item data-date="' + esc(e["effective"]) + '" data-product="' + esc(e["category"])
                    + '" data-kind="' + " ".join(kinds) + '">'
                    '<div class="rm-date"><time datetime="' + esc(e["effective"]) + '">' + fmt_date(e["effective"]) + '</time><span class="rm-when" data-rm-when></span></div>'
                    '<div class="rm-body"><p class="rm-tags">' + tags + '</p>'
                    '<h3><a href="' + rel + esc(e["u"]) + '">' + esc(e["title"]) + "</a></h3>"
                    + ("<p class=\"rm-note\"><b>Timing:</b> " + esc(e["effective_note"]) + "</p>" if e.get("effective_note") else "")
                    + '<p class="rm-links fine"><a href="' + rel + esc(e["u"]) + '">Tenant Recipes article</a>'
                    + (' · <a href="' + esc(prim["url"]) + '">Primary source: ' + esc(prim.get("title") or "Microsoft") + "</a>" if prim.get("url") else "")
                    + "</p></div></li>")
        out += '<section class="rm-group" data-rm-group aria-labelledby="rm-' + ym + '"><h2 id="rm-' + ym + '">' + label + '</h2><ol class="rm-list">' + lis + "</ol></section>"
    upcoming = len([e for e in items if e["effective"] >= today])
    crumbs = [("Home", rel + "index.html"), ("News", rel + "news/index.html"), ("Roadmap & deadlines", None)]
    hero = T.page_hero(rel, T.crumbs_dark(rel, RM_PATH, crumbs), T.icon("calendar") + "News · Roadmap",
                       "Microsoft 365 roadmap &amp; deadlines tracker",
                       "Upcoming and past Microsoft 365 changes with a known effective date, from our fact-checked news items. Filter by product, time window and type, and subscribe to deadlines in your calendar.", kind="page")
    return (hero + '<main class="wrap pg"><div class="doc p4-roadmap" data-rm>'
            '<div class="nw-ics-bar" role="region" aria-label="Calendar subscription"><div class="nw-ics-txt">' + T.icon("calendar")
            + '<div><strong>Upcoming M365 deadlines in your calendar</strong><span>' + str(len(dl_ids)) + ' scheduled retirements, enforcements and default-on changes.</span></div></div>'
            '<a class="btn nw-ics-btn" href="' + rel + 'deadlines.ics">Subscribe to deadlines (.ics)</a></div>'
            '<form class="p4-filters" autocomplete="off">'
            '<div class="ap-f"><label for="rm-q">Search</label><input id="rm-q" type="search" placeholder="e.g. passkey, Outlook, SharePoint"></div>'
            '<div class="ap-f"><label for="rm-product">Product / category</label><select id="rm-product"><option value="">All products</option>' + opts + "</select></div>"
            '<div class="ap-f"><label for="rm-window">Time window</label><select id="rm-window"><option value="upcoming" selected>Upcoming</option><option value="quarter">This quarter</option><option value="90">Next 90 days</option><option value="past">Past / effective</option><option value="all">All dates</option></select></div>'
            '<div class="ap-f"><label for="rm-kind">Type</label><select id="rm-kind"><option value="">All types</option><option value="retirement">Retirements</option><option value="deadline">Deadlines &amp; enforcement</option><option value="change">Other changes</option></select></div>'
            '<button type="button" class="btn" id="rm-reset">Reset</button></form>'
            '<p class="p3-status" id="rm-count" role="status" aria-live="polite">' + str(upcoming) + " upcoming changes</p>"
            '<p class="fine" id="rm-empty" hidden>No changes match these filters.</p>'
            + out +
            '<p class="fine">Dates are the effective dates recorded in our news items; rollout dates can move, so always check the linked primary source. '
            'Items without a recorded effective date are listed on the <a href="' + rel + 'news/index.html">News &amp; retirements</a> page.</p>'
            '</div><script src="' + rel + 'assets/roadmap.js" defer></script></main>')


# ------------------------------------------------------------------ build hooks
def build(page, fmt_date, signup, SITE_NAME, R, NW, today):
    import build_trust as T
    pages = [
        page(RECIPES_PATH, "Microsoft 365 admin recipes: essential and recently updated | " + SITE_NAME,
             "Browse Tenant Recipes' Microsoft 365 admin recipes: recommended essential baseline recipes, recently updated recipes and all recipes by category.",
             lambda rel: recipes_index_body(T, rel, R, fmt_date)),
        page(CG_PATH, "Configuration Generator & Conditional Access Policy Builder | " + SITE_NAME,
             "Build a Conditional Access policy from a form and get ready-to-review Graph JSON, YAML or PowerShell, with presets, break-glass exclusion and report-only mode.",
             lambda rel: config_body(T, rel, fmt_date, signup)),
        page(SC_PATH, "Microsoft 365 Security Configuration Checker | " + SITE_NAME,
             "Interactive Microsoft 365 security checklist for baseline, Entra ID, Conditional Access, PIM and authentication methods, with readiness score and export.",
             lambda rel: checker_body(T, rel, fmt_date, signup)),
        page(GP_PATH, "Microsoft Graph Permission Explorer | " + SITE_NAME,
             "Search and filter verified Microsoft Graph permissions by delegated or application type, admin consent and workload, with least-privilege guidance.",
             lambda rel: graph_body(T, rel, fmt_date, signup)),
        page(AN_PATH, "Azure Resource Naming Generator (Cloud Adoption Framework) | " + SITE_NAME,
             "Generate Azure resource names with Cloud Adoption Framework abbreviations and validate them against Azure naming rules, for a whole workload at once.",
             lambda rel: azure_body(T, rel, fmt_date, signup)),
        page(JD_PATH, "JSON Comparison / Diff Tool for Microsoft 365 admins | " + SITE_NAME,
             "Compare two JSON documents such as Conditional Access or Intune policy exports: normalized key order and added, removed and changed paths with old and new values.",
             lambda rel: diff_body(T, rel, fmt_date, signup)),
        page(LC_PATH, "Microsoft 365 License & Capability Calculator | " + SITE_NAME,
             "Estimate monthly and annual Microsoft 365 license costs with editable seat prices and compare security capabilities across Business, E3, E5, Entra and Intune plans.",
             lambda rel: license_body(T, rel, fmt_date, signup)),
        page(RM_PATH, "Microsoft 365 roadmap & deadlines tracker | " + SITE_NAME,
             "Filterable timeline of upcoming and past Microsoft 365 changes with effective dates, by product and type, with links to articles, primary sources and the deadlines calendar.",
             lambda rel: roadmap_body(T, rel, NW, fmt_date, today)),
    ]
    print("UX Pack 4 pages: " + str(len(pages)))
    return pages


def search_docs():
    docs = [{"t": "Microsoft 365 admin recipes overview", "k": "Page", "c": "Recipes", "u": RECIPES_PATH,
             "s": "Recommended essential baseline recipes, recently updated recipes and all recipes by category, with technical level and implementation time.",
             "x": "recipes overview essential recommended recently updated level beginner intermediate advanced implementation time"},
            {"t": "Microsoft 365 roadmap & deadlines tracker", "k": "Page", "c": "News", "u": RM_PATH,
             "s": "Filterable timeline of upcoming and past Microsoft 365 changes with effective dates, by product and type, linked to the deadlines calendar.",
             "x": "roadmap tracker deadlines timeline effective date retirement enforcement upcoming quarter calendar ics"}]
    keys = {
        CG_PATH: "configuration generator conditional access policy builder ca policy json yaml powershell new-mgidentityconditionalaccesspolicy break-glass report-only",
        SC_PATH: "security configuration checker checklist readiness score baseline entra identity conditional access pim break-glass authentication methods export markdown",
        GP_PATH: "graph permission explorer permissions delegated application admin consent least privilege scopes",
        AN_PATH: "azure naming generator convention caf cloud adoption framework abbreviation resource group key vault storage account",
        JD_PATH: "json diff compare comparison policy export conditional access intune added removed changed",
        LC_PATH: "license calculator licensing cost seats price business premium e3 e5 entra p1 p2 intune copilot capability matrix",
    }
    for p, _, t, d, _ in TOOLS4:
        docs.append({"t": t.replace("&amp;", "&"), "k": "Tool", "c": "Microsoft 365 admin", "u": p, "s": d.replace("&amp;", "&"), "x": keys[p]})
    return docs
