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
        "tools": [COP, M365],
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

_set("copilot", COP)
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

TOOLS = [CA, SEC, WEB, M365, COP, MAIL]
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
    if unmapped:
        sys.exit("related_links: pages without a topic cluster: " + ", ".join(unmapped))
    print(f"related_links: section added to {added} pages, {skipped} already done" + (f", fewer than {MIN_LINKS} links on: {', '.join(thin)}" if thin else ""))


if __name__ == "__main__":
    main()
