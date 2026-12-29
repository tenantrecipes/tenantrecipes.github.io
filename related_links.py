"""Topic clusters and the shared "Related tools & guides" section (draft/topic-clusters, 2026-12-28).

Post-build step, run from build.py after tools/add_pdf_export.py and before tools/security_meta.py.
One component for every guide, recipe and interactive check: it looks up the page's topic cluster and
adds 3-5 closely matched links (a matching check first, then guides and recipes in the same cluster).
Targets the page already links to in its content are skipped, so nothing is listed twice.
Only links and classes are added (no script, no inline style), so the strict CSP is unchanged."""
import html, os, pathlib, re, sys, urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent
DIST = pathlib.Path(os.environ["TR_DIST"]).resolve() if os.environ.get("TR_DIST") else ROOT / "dist"
E = html.escape

CA, SEC, WEB, M365, COP, MAIL = ("tools/conditional-access-check/", "tools/security-check/", "tools/website-security-check/",
                                 "tools/m365-self-assessment/", "tools/copilot-readiness-check/", "tools/mail-dns-checker.html")
TOOL_TITLES = {
    CA: "Conditional Access policy check",
    SEC: "Domain & Microsoft 365 security check",
    WEB: "Website security headers & TLS check",
    M365: "Microsoft 365 security self-assessment",
    COP: "Copilot & M365 oversharing readiness check",
    "tools/ai-tool-risk-triage/": "AI Tool Risk Triage & Approval Template",
    MAIL: "Mail DNS checker",
}

def g(slug): return f"guides/{slug}.html"
def r(slug): return f"recipes/{slug}.html"

# Core topic clusters. "tools" = the checks to try, "pages" = guides and recipes in the cluster (best matches first).
CLUSTERS = {
    "ca": {
        "label": "Conditional Access & Entra ID",
        "tools": [CA, M365],
        "pages": [g("conditional-access-baseline-report-only-to-enforced"), r("ca-report-only-first"), r("ca-break-glass"),
                  r("ca-block-legacy-auth"), r("ca-production-lockout-mistakes"), g("entra-phishing-resistant-mfa-passkeys"), g("entra-id-protection-risk-policies"),
                  r("ca-require-mfa-copilot"), r("ca-risk-based-ai"), r("ca-compliant-device-ai"), r("ca-sign-in-frequency-ai"),
                  r("ca-managed-risk-remediation-policy"), r("entra-sms-voice-retirement-passkeys"),
                  g("entra-pim-admin-roles-just-in-time"), r("pim-least-privilege-daily-ops"), g("entra-guest-access-cross-tenant-settings"),
                  g("entra-app-consent-governance"), r("entra-user-consent-restrict"), g("entra-private-access-vpn-replacement"),
                  g("mdca-session-control-unmanaged-devices"), g("entra-connect-sync-hardening"), r("zero-trust-assessment-readonly"),
                  g("cloud-hardening-adversary-emulation"), g("macos-platform-sso-entra-intune"), r("sharepoint-otp-retirement-b2b")],
    },
    "intune": {
        "label": "Intune & Windows endpoints",
        "tools": [M365],
        "pages": [g("intune-windows-compliance-require-compliant-device"), g("intune-app-protection-policies-byod"), g("defender-asr-rules-intune-audit-to-block"), r("intune-compliance-baseline"), r("intune-devices-stay-noncompliant"),
                  g("windows-laps-intune"), g("windows-11-cis-hardening"), r("ca-compliant-device-ai"),
                  r("autopilot-device-preparation-entra-join"), r("autopilot-register-hash-corporate-identifiers"), r("autopilot-troubleshoot-enrollment"),
                  g("macos-ade-enrollment-intune"), g("macos-filevault-firewall-compliance-intune"), g("apple-software-updates-ddm-intune"),
                  r("intune-windows-autopatch"), r("intune-win32-install-test-windows-sandbox"), r("intune-deploy-m365-apps-channel"),
                  r("intune-windows-remote-lock-preview"), r("intune-app-protection-copilot"), r("intune-edge-policies-ai"), r("intune-copilot-key-windows"),
                  g("admin-by-request-endpoint-privilege"), g("admin-by-request-intune-win32-packaging"), g("defender-endpoint-onboarding-intune-edr"),
                  r("windows-refs-removable-media-audit"), g("windows-server-2025-hardening-six-layers"), g("tiered-windows-ad-hardening")],
    },
    "copilot": {
        "label": "Copilot & Purview",
        "tools": [COP, "tools/ai-tool-risk-triage/", M365],
        "pages": [g("secure-copilot-rollout"), g("stop-sharepoint-teams-oversharing-copilot"), r("copilot-readiness-checklist"), g("copilot-license-checks"),
                  r("purview-oversharing-assessment"), g("purview-dlp-exchange-teams-simulation-to-block"), r("purview-sensitivity-labels-copilot"),
                  r("purview-dlp-copilot-location"), r("sharepoint-restricted-content-discovery"), r("purview-audit-copilot"), r("purview-retention-copilot"),
                  r("copilot-pilot-group-licensing"), r("copilot-assign-license-graph"), r("copilot-web-grounding-control"), r("copilot-adoption-hub"),
                  g("enterprise-ai-governance"), g("enterprise-ai-service-approval"), r("copilot-studio-dlp"), r("copilot-studio-auth"),
                  r("copilot-studio-environment-strategy"), r("agents-inventory-admin-center"), r("agents-integrated-apps"),
                  r("agents-restrict-blueprint-creation"), r("ca-require-mfa-copilot"), r("intune-app-protection-copilot"),
                  r("copilot-teams-meeting-transcription"), r("copilot-usage-report"), r("copilot-usage-graph"), r("license-inventory-script"),
                  r("copilot-chat-pay-as-you-go")],
    },
    "mail": {
        "label": "Mail, DNS & web security",
        "tools": [MAIL, SEC, WEB],
        "pages": [g("m365-email-authentication-spf-dkim-dmarc"), g("dnssec-caa-microsoft-365-domains"), g("exchange-online-mta-sts-tls-rpt-bimi"),
                  g("microsoft-365-dns-records-autodiscover-intune-teams"), g("secure-your-website"), g("smtp-auth-basic-retirement"),
                  g("exchange-online-outbound-spam-auto-forwarding"), g("defender-office-365-preset-policies-safe-links-attachments"),
                  r("mdo-recipient-conditions-or-audit"), r("defender-teams-zap-qr-phishing"), r("exchange-ews-cross-tenant-sharing-inventory"),
                  g("external-attack-surface-osint")],
    },
    "defender": {
        "label": "Defender & threat protection",
        "tools": [M365],
        "pages": [g("defender-endpoint-onboarding-intune-edr"), g("defender-asr-rules-intune-audit-to-block"), g("defender-office-365-preset-policies-safe-links-attachments"),
                  r("defender-teams-zap-qr-phishing"), r("mdi-rce-custom-detection-replacement"), g("microsoft-365-audit-log-incident-ready"),
                  r("mdo-recipient-conditions-or-audit"), r("ntlm-signing-phase2-readiness"), g("purple-team-hybrid-identity"),
                  g("pivot-lateral-movement-segmented"), g("adcs-hardening-tier0"), g("cloud-hardening-adversary-emulation"),
                  g("external-attack-surface-osint")],
    },
    "infra": {
        "label": "Servers, patching & hybrid infrastructure",
        "tools": [M365],
        "pages": [g("azure-arc-onboarding-enterprise-scale"), g("azure-update-manager-enterprise-patching"), g("arc-update-manager-weekend-waves"),
                  g("windows-server-2025-hardening-six-layers"), g("tiered-windows-ad-hardening"), g("cloud-native-ad-decommission"),
                  g("azure-devops-hardening-key-eater"), g("patch-azure-devops-server-25h2"), g("adcs-hardening-tier0"),
                  g("entra-connect-sync-hardening"), r("ntlm-signing-phase2-readiness")],
    },
}

# Primary cluster per page. Pages not listed fall back to the first cluster that contains them.
PRIMARY = {}
def _set(cluster, *paths):
    for p in paths:
        PRIMARY[p] = cluster

_set("copilot", COP, "tools/ai-tool-risk-triage/")
_set("ca", CA, g("conditional-access-baseline-report-only-to-enforced"), g("entra-phishing-resistant-mfa-passkeys"),
     g("entra-id-protection-risk-policies"), g("entra-pim-admin-roles-just-in-time"), g("entra-guest-access-cross-tenant-settings"), g("entra-app-consent-governance"),
     g("entra-private-access-vpn-replacement"), g("mdca-session-control-unmanaged-devices"), g("entra-connect-sync-hardening"),
     g("cloud-hardening-adversary-emulation"), g("macos-platform-sso-entra-intune"),
     *[r(x) for x in ("ca-report-only-first", "ca-break-glass", "ca-block-legacy-auth", "ca-production-lockout-mistakes", "ca-require-mfa-copilot",
                      "ca-risk-based-ai", "ca-compliant-device-ai", "ca-sign-in-frequency-ai", "ca-managed-risk-remediation-policy",
                      "entra-sms-voice-retirement-passkeys", "pim-least-privilege-daily-ops", "entra-user-consent-restrict",
                      "zero-trust-assessment-readonly", "sharepoint-otp-retirement-b2b")])
_set("intune", *[g(x) for x in ("intune-windows-compliance-require-compliant-device", "intune-app-protection-policies-byod", "windows-laps-intune", "windows-11-cis-hardening",
                                "macos-ade-enrollment-intune", "macos-filevault-firewall-compliance-intune", "apple-software-updates-ddm-intune",
                                "admin-by-request-endpoint-privilege", "admin-by-request-intune-win32-packaging")],
     *[r(x) for x in ("intune-compliance-baseline", "intune-devices-stay-noncompliant", "autopilot-device-preparation-entra-join",
                      "autopilot-register-hash-corporate-identifiers", "autopilot-troubleshoot-enrollment", "intune-windows-autopatch",
                      "intune-win32-install-test-windows-sandbox", "intune-deploy-m365-apps-channel", "intune-windows-remote-lock-preview",
                      "intune-app-protection-copilot", "intune-edge-policies-ai", "intune-copilot-key-windows", "windows-refs-removable-media-audit")])
_set("copilot", *[g(x) for x in ("secure-copilot-rollout", "stop-sharepoint-teams-oversharing-copilot", "copilot-license-checks", "purview-dlp-exchange-teams-simulation-to-block",
                                 "enterprise-ai-governance", "enterprise-ai-service-approval")],
     *[r(x) for x in ("copilot-readiness-checklist", "purview-oversharing-assessment", "purview-sensitivity-labels-copilot", "purview-dlp-copilot-location",
                      "sharepoint-restricted-content-discovery", "purview-audit-copilot", "purview-retention-copilot", "copilot-pilot-group-licensing",
                      "copilot-assign-license-graph", "copilot-web-grounding-control", "copilot-adoption-hub", "copilot-studio-dlp", "copilot-studio-auth",
                      "copilot-studio-environment-strategy", "agents-inventory-admin-center", "agents-integrated-apps", "agents-restrict-blueprint-creation",
                      "copilot-teams-meeting-transcription", "copilot-usage-report", "copilot-usage-graph", "license-inventory-script",
                      "copilot-chat-pay-as-you-go", "prompt-1", "prompt-2", "prompt-3", "prompt-4")])
_set("mail", MAIL, SEC, WEB, *[g(x) for x in ("m365-email-authentication-spf-dkim-dmarc", "dnssec-caa-microsoft-365-domains",
                                              "exchange-online-mta-sts-tls-rpt-bimi", "microsoft-365-dns-records-autodiscover-intune-teams",
                                              "secure-your-website", "smtp-auth-basic-retirement", "exchange-online-outbound-spam-auto-forwarding")],
     r("exchange-ews-cross-tenant-sharing-inventory"))
_set("defender", g("defender-endpoint-onboarding-intune-edr"), g("defender-asr-rules-intune-audit-to-block"), g("defender-office-365-preset-policies-safe-links-attachments"),
     g("microsoft-365-audit-log-incident-ready"), g("purple-team-hybrid-identity"), g("pivot-lateral-movement-segmented"),
     g("external-attack-surface-osint"), r("defender-teams-zap-qr-phishing"), r("mdi-rce-custom-detection-replacement"),
     r("mdo-recipient-conditions-or-audit"))
_set("infra", *[g(x) for x in ("azure-arc-onboarding-enterprise-scale", "azure-update-manager-enterprise-patching", "arc-update-manager-weekend-waves",
                               "windows-server-2025-hardening-six-layers", "tiered-windows-ad-hardening", "cloud-native-ad-decommission",
                               "azure-devops-hardening-key-eater", "patch-azure-devops-server-25h2", "adcs-hardening-tier0")],
     r("ntlm-signing-phase2-readiness"))

TOOLS = [CA, SEC, WEB, M365, COP, "tools/ai-tool-risk-triage/", MAIL]
# The self-assessment spans every Microsoft 365 topic: show one strong guide per cluster instead of one cluster only.
WEB_PAGES = {g("secure-your-website"), g("external-attack-surface-osint")}

M365_PICKS = [g("conditional-access-baseline-report-only-to-enforced"), g("secure-copilot-rollout"),
              g("intune-windows-compliance-require-compliant-device"), g("m365-email-authentication-spf-dkim-dmarc"),
              g("defender-endpoint-onboarding-intune-edr")]

KIND = {"guides/": "Guide", "recipes/": "Recipe", "tools/": "Tool"}
MAX_LINKS, MIN_LINKS = 5, 3


def norm(p):
    p = p.lstrip("/")
    return p + "index.html" if p.endswith("/") or p == "" else p


def key(path):
    return path[:-len("index.html")] if path.endswith("/index.html") else path


def cluster_of(path):
    path = key(path)
    if path in PRIMARY:
        return PRIMARY[path]
    for cid, c in CLUSTERS.items():
        if path in c["pages"]:
            return cid
    return None


def content_links(page, html_text):
    """Internal targets linked from the page content (site header, What's new panel and footer excluded)."""
    body = re.sub(r"<header.*?</header>", "", html_text, flags=re.S)
    body = re.sub(r"<footer.*?</footer>", "", body, flags=re.S)
    body = re.sub(r'<div class="wn" id="wn">.*?</ol></div>', "", body, flags=re.S)
    out = set()
    for h in re.findall(r'href="([^"#?]+)', body):
        if h.startswith(("http", "mailto", "data:", "javascript", "tel")):
            continue
        out.add(key(norm(urllib.parse.urljoin("/" + page, h))))
    return out


def title_of(path):
    if path in TOOL_TITLES:
        return TOOL_TITLES[path]
    f = DIST / path
    m = re.search(r"<h1[^>]*>(.*?)</h1>", f.read_text(errors="ignore"), re.S)
    t = html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip() if m else path
    return re.sub(r"\s+", " ", t)


def kind_of(path):
    if path in TOOL_TITLES:
        return "Try the check"
    return "Guide" if path.startswith("guides/") else "Recipe"


def pick(page, linked):
    page = key(page)
    if page == M365:
        cands = M365_PICKS
    else:
        cid = cluster_of(page)
        if not cid:
            return None, []
        c = CLUSTERS[cid]
        tools = [] if page in TOOLS else list(c["tools"][:2])
        if page in WEB_PAGES:   # website-focused pages: the website headers check first
            tools = [WEB] + [t for t in tools if t != WEB][:1]
        pages = [p for p in c["pages"] if p != page]
        # rotate so neighbouring pages in a cluster do not all show the same first items
        if page in c["pages"] and len(pages) > 1:
            i = c["pages"].index(page)
            pages = pages[i:] + pages[:i]
        cands = tools + pages
    out = []
    for t in cands:
        if t == page or t in linked or t in out or not (DIST / t).exists():
            continue
        out.append(t)
        if len(out) == MAX_LINKS:
            break
    return cluster_of(page), out


def render(page, cid, targets):
    rel = "../" * page.count("/")
    label = CLUSTERS[cid]["label"] if cid else "Microsoft 365"
    if page.rstrip("/").endswith("tools/m365-self-assessment"):
        label = "Microsoft 365 security"
    items = "".join(
        f'<li><a href="{rel}{t}"><span class="tr-rel-k{" tr-rel-tool" if t in TOOL_TITLES else ""}">{kind_of(t)}</span>'
        f'<span class="tr-rel-t">{E(title_of(t))}</span></a></li>' for t in targets)
    return (f'<section class="tr-rel{"" if page.startswith("recipes/") else " wrap"}" id="topic-links" aria-labelledby="tr-rel-h" data-cluster="{cid or "m365"}">'
            f'<div class="tr-rel-in"><p class="tr-rel-c">{E(label)}</p><h2 id="tr-rel-h">Related tools &amp; guides</h2>'
            f'<ul class="tr-rel-l">{items}</ul></div></section>\n')


def targets_for_pages():
    out = []
    for d in ("guides", "recipes"):
        for f in sorted((DIST / d).glob("*.html")):
            if f.name != "index.html":
                out.append(f"{d}/{f.name}")
    out += [norm(t) for t in TOOLS]
    return out


def insert(page, text, block):
    if page.startswith("recipes/"):   # inside the article column, after the existing related/cluster box
        i = text.rfind("</article>")
        return text[:i] + block + text[i:] if i >= 0 else None
    i = text.find('<section class="tr-pdf')
    if i < 0:
        i = text.rfind("</main>")
    return text[:i] + block + text[i:] if i >= 0 else None



# ------------------------------------------------------------------ Hub pages: shared "Start here" + topic-cluster filter
# One component for /guides/, /recipes/ and /tools/ (draft/hub-cluster-filters, 2026-12-28).
# Adds a curated "Start here" row and cluster chips (All + the clusters that have items on that page, with counts).
# Filtering runs in assets/ui.js (one generic handler, no inline script); styles are shared classes in assets/style.css.
HUB_LABELS = {
    "copilot": "Copilot, AI &amp; Purview",
    "ca": "Entra &amp; Conditional Access",
    "intune": "Intune &amp; Devices",
    "defender": "Defender &amp; Security",
    "mail": "Exchange, Mail &amp; Web",
    "infra": "Servers &amp; Hybrid",
}
HUB_ORDER = ["copilot", "ca", "intune", "defender", "mail", "infra"]

# Curated entry points per overview page: (target, short title, why start here).
HUB_START = {
    "guides/index.html": ("New to the guides? Start with these", [
        (g("conditional-access-baseline-report-only-to-enforced"), "Conditional Access baseline", "Build a safe baseline: report-only first, then enforce."),
        (g("intune-app-protection-policies-byod"), "Intune app protection for BYOD", "Protect work data in apps on personal devices, without enrolment."),
        (g("secure-copilot-rollout"), "Secure Copilot rollout", "Fix oversharing, labels and DLP before Copilot goes wide."),
        (g("enterprise-ai-governance"), "Enterprise AI governance", "Approve, govern and monitor AI tools across the organisation."),
    ]),
    "recipes/index.html": ("New to the recipes? Start with these", [
        (r("ca-break-glass"), "Break-glass accounts", "The safety net for every Conditional Access change."),
        (r("ca-report-only-first"), "Report-only first", "Test Conditional Access policies before you enforce them."),
        (r("purview-oversharing-assessment"), "Oversharing assessment", "Find overshared content before a Copilot rollout."),
        (r("intune-compliance-baseline"), "Intune compliance baseline", "Define device compliance before you require it."),
    ]),
    "tools/index.html": ("New to the tools? Start with these", [
        (M365, "Microsoft 365 self-assessment", "Score identity, devices, email, data, Copilot and logging."),
        (CA, "Conditional Access policy check", "Check break-glass exclusions and baseline coverage in your browser."),
        ("ai/readiness-check/", "Enterprise AI readiness check", "Governance checklist for AI tools, data, identity and approval."),
        (SEC, "Domain &amp; Microsoft 365 security check", "Graded report on a domain's public email and DNS records."),
    ]),
}
HUB_NOUN = {"guides/index.html": "items", "recipes/index.html": "recipes", "tools/index.html": "tools"}

# Recipe category cards on /guides/ (they link to the home page library) -> clusters of the recipes in that category.
GUIDE_RECIPE_CATS = {
    "Copilot rollout &amp; governance": "copilot",
    "Conditional Access for AI": "ca",
    "Intune &amp; devices for AI": "intune",
    "Purview, DLP &amp; data security for Copilot": "copilot",
    "Identity &amp; threat protection": "ca defender mail infra",
    "Agents &amp; Copilot Studio governance": "copilot ca",
    "Licensing &amp; reporting": "copilot",
    "Admin prompt templates": "copilot",
}

# Tools on /tools/: explicit cluster per tool where the catalogue category is mixed, otherwise by category.
TOOL_CLUSTERS = {
    "tools/security-check/": "mail", "tools/website-security-check/": "mail", "tools/m365-self-assessment/": "ca",
    "tools/conditional-access-check/": "ca", "ai/readiness-check/": "copilot", "tools/copilot-readiness-check/": "copilot", "tools/ai-tool-risk-triage/": "copilot", "tools/mail-dns-checker.html": "mail",
    "tools/config-generator.html": "ca", "tools/security-checker.html": "ca", "tools/graph-permissions.html": "ca",
    "tools/azure-naming.html": "infra", "tools/json-diff.html": "ca intune", "tools/license-calculator.html": "copilot",
    "tools/json-formatter.html": "ca intune", "tools/jwt-decoder.html": "ca", "tools/powershell-builder.html": "ca intune",
    "tools/orca.html": "mail", "tools/pnp-onedrive-overquota-report.html": "copilot", "tools/ksj-sharepoint-permissions-report.html": "copilot",
    "tools/garak.html": "copilot", "tools/sandbox-mcp.html": "copilot", "tools/reset-exchangeaspnetkeys.html": "mail",
    "tools/azure-devops-service-connection-trust-review.html": "infra", "tools/enterprise-ai-approved-inventory.html": "copilot",
    "tools/intune-max-os-version-audit.html": "intune", "tools/iis-forms-auth-url-authz-inventory.html": "infra",
    "tools/copilot-cowork-agent-egress-review.html": "copilot", "tools/purview-agent-role-assignment-check.html": "copilot",
    "tools/sharepoint-content-editor-linked-file-check.html": "copilot", "tools/windows-telnet-client-inventory.html": "infra",
}
TOOL_CAT_CLUSTERS = {
    "domain-email": "mail", "external-exposure": "defender", "m365-entra": "ca", "active-directory": "infra",
    "vulnerability-scanning": "defender", "web-apps": "mail", "client-hardening": "intune", "leaks-threat-intel": "defender",
    "credential-access": "defender", "lateral-movement": "defender", "cloud-assessment": "defender", "pivoting": "defender",
    "detection-dfir": "defender", "methods": "defender",
}


def _hub_target(page, href):
    return key(norm(urllib.parse.urljoin("/" + page, html.unescape(href))))


def _tag(open_tag, clusters, item_key):
    return open_tag[:-1] + ' data-hub-item data-hub-clusters="' + (clusters or "") + '" data-hub-key="' + E(html.unescape(item_key), quote=True) + '">'


def _hub_guides(text):
    text = re.sub(r'<a class="card card-lg" href="([^"/]+\.html)">',
                  lambda m: _tag(m.group(0), cluster_of("guides/" + m.group(1)), "guides/" + m.group(1)), text)

    def cat(m):
        name = m.group(2)
        if name not in GUIDE_RECIPE_CATS:
            sys.exit("hub filters: unmapped recipe category on guides hub: " + name)
        return _tag(m.group(1), GUIDE_RECIPE_CATS[name], "cat/" + name) + m.group(0)[len(m.group(1)):]
    return re.sub(r'(<a class="card" href="\.\./index\.html\#library"><div class="tag">Recipe[^<]*</div><h3>)([^<]+)</h3>', cat, text)


def _hub_recipes(text):
    def art(m):
        h = re.search(r'href="([^"]+recipes/[^"]+\.html)"', m.group(0))
        t = _hub_target("recipes/index.html", h.group(1))
        return _tag(m.group(1), cluster_of(t), t) + m.group(0)[len(m.group(1)):]
    text = re.sub(r'(<article class="card p4-rc">).*?</article>', art, text, flags=re.S)

    def li(m):
        t = _hub_target("recipes/index.html", m.group(3))
        return _tag("<li>", cluster_of(t), t) + m.group(0)[4:]
    return re.sub(r'(<li>)(<a href="(\.\./recipes/[^"]+\.html)">)', li, text)


def _tool_clusters(target, cat):
    if target in TOOL_CLUSTERS:
        return TOOL_CLUSTERS[target]
    if cat in TOOL_CAT_CLUSTERS:
        return TOOL_CAT_CLUSTERS[cat]
    sys.exit("hub filters: unmapped tool on tools hub: %s (%s)" % (target, cat))


def _hub_tools(text):
    def art(m):
        h = re.search(r'href="([^"]+)"', m.group(0))
        t = _hub_target("tools/index.html", h.group(1))
        return _tag(m.group(1), _tool_clusters(t, None), t) + m.group(0)[len(m.group(1)):]
    text = re.sub(r'(<article class="card fc-card">).*?</article>', art, text, flags=re.S)

    def card(m):
        t = _hub_target("tools/index.html", m.group(2))
        return _tag(m.group(0), _tool_clusters(t, m.group(1)), t)
    return re.sub(r'<a class="card tl-card" data-cat="([^"]+)" href="([^"]+)">', card, text)


def hub_component(page, items):
    rel = "../"
    title, picks = HUB_START[page]
    missing = [p for p, _, _ in picks if not (DIST / p).exists()]
    if missing:
        sys.exit("hub filters: missing Start here targets: " + ", ".join(missing))
    lis = "".join(
        '<li><a href="' + rel + p + '"><span class="hub-n" aria-hidden="true">' + str(i) + '</span><span class="hub-t"><strong>' + t + '</strong>'
        '<span class="hub-d">' + d + '</span></span></a></li>' for i, (p, t, d) in enumerate(picks, 1))
    start = ('<section class="hub-start" id="start-here" aria-labelledby="hub-start-h"><p class="hub-k">Start here</p>'
             '<h2 id="hub-start-h">' + title + '</h2><ol class="hub-start-l">' + lis + '</ol></section>')
    counts = {}
    for k, cl in items.items():
        for c in cl.split():
            counts[c] = counts.get(c, 0) + 1
    noun = HUB_NOUN[page]
    chips = ('<button type="button" class="chip on" data-hub-topic="all" aria-pressed="true">All <span>' + str(len(items)) + '</span></button>'
             + "".join('<button type="button" class="chip" data-hub-topic="' + c + '" aria-pressed="false">' + HUB_LABELS[c] + ' <span>' + str(counts[c]) + '</span></button>'
                       for c in HUB_ORDER if counts.get(c)))
    filt = ('<div class="hub-filter" data-hub-filter data-hub-noun="' + noun + '"><p class="hub-k" id="hub-filter-h">Filter by topic</p>'
            '<div class="chips hub-chips" role="group" aria-labelledby="hub-filter-h">' + chips + '</div>'
            '<p class="hub-count fine" data-hub-count aria-live="polite">Showing all ' + str(len(items)) + ' ' + noun + '</p></div>')
    return start + filt, counts


def hub_pages():
    done = []
    for page, tagger in (("guides/index.html", _hub_guides), ("recipes/index.html", _hub_recipes), ("tools/index.html", _hub_tools)):
        f = DIST / page
        text = f.read_text()
        if "data-hub-filter" in text:
            continue
        text = tagger(text)
        items = {}
        for cl, k in re.findall(r'data-hub-clusters="([^"]*)" data-hub-key="([^"]+)"', text):
            items[k] = cl
        block, counts = hub_component(page, items)
        m = re.search(r"<main[^>]*>", text)
        if not m:
            sys.exit("hub filters: no <main> in " + page)
        text = text[:m.end()] + block + text[m.end():]
        f.write_text(text)
        done.append("%s: %d items, %d tagged (%s)" % (page, len(items), text.count("data-hub-item"),
                    ", ".join("%s=%d" % (c, counts[c]) for c in HUB_ORDER if counts.get(c))))
    print("hub filters: " + "; ".join(done) if done else "hub filters: already added")


def main():
    missing = [p for c in CLUSTERS.values() for p in c["pages"] + c["tools"] if not (DIST / p).exists()]
    if missing:
        sys.exit("related_links: unknown pages in clusters: " + ", ".join(missing))
    added, skipped, unmapped, thin = 0, 0, [], []
    for page in targets_for_pages():
        f = DIST / page
        text = f.read_text()
        if 'id="topic-links"' in text:
            skipped += 1
            continue
        cid, picks = pick(page, content_links(page, text))
        if cid is None and key(page) != M365:
            unmapped.append(page)
            continue
        if len(picks) < MIN_LINKS:
            thin.append(f"{page} ({len(picks)})")
        if not picks:
            continue
        new = insert(page, text, render(page, cid, picks))
        if new is None:
            sys.exit(f"related_links: no insertion point in {page}")
        f.write_text(new)
        added += 1
    hub_pages()
    if unmapped:
        sys.exit("related_links: pages without a topic cluster: " + ", ".join(unmapped))
    print(f"related_links: section added to {added} pages, {skipped} already done" + (f", fewer than {MIN_LINKS} links on: {', '.join(thin)}" if thin else ""))


if __name__ == "__main__":
    main()
