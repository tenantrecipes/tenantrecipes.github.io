"""Automated domain & Microsoft 365 security check (/tools/security-check/). PROTOTYPE on draft/automated-checks.

The check runs in the visitor's browser (assets/security-check.js): public DNS over HTTPS and the public
Entra discovery document. The "Email me this report" form posts to the report Worker only when the visitor
submits it. REPORT_ENDPOINT / REPORT_SITEKEY are empty and REPORT_EMAIL_ENABLED is False by default, so the email form is not rendered at all.
Local preview: TR_REPORT_ENDPOINT=http://localhost:8790 TR_REPORT_SITEKEY=<Turnstile test key> TR_PREVIEW=1.
"""
from html import escape as E
import os
import build_trust as T
import site_config as C

PATH = "tools/security-check/index.html"
PUBLISHED = "2026-12-14"
VERIFIED = "2026-12-14"
TITLE = "Domain & Microsoft 365 security check"
LEAD = ("Enter a domain and get a report on its public email, DNS and Microsoft 365 setup: SPF, DKIM, DMARC, "
        "MTA-STS, TLS-RPT, BIMI, CAA, DNSSEC, Autodiscover, Intune enrollment records, Teams records and whether "
        "the domain is registered in a Microsoft Entra tenant. Download the report as HTML or save it as a PDF from your browser.")
DESC = ("Free automated check of a domain's public email and Microsoft 365 DNS records: SPF, DKIM, DMARC, MTA-STS, "
        "TLS-RPT, BIMI, CAA, DNSSEC, Autodiscover, Intune enrollment, Teams and Entra tenant discovery. Report with "
        "grade, fixes and links.")

ENDPOINT = (getattr(C, "REPORT_ENDPOINT", "") or "").strip().rstrip("/")
SITEKEY = (getattr(C, "REPORT_SITEKEY", "") or "").strip()
EMAIL_ON = bool(getattr(C, "REPORT_EMAIL_ENABLED", False)) and bool(ENDPOINT)   # feature flag, see site_config.py


def body(rel, fmt_date, preview=False):
    banner = ""
    local = ENDPOINT.startswith(("http://127.", "http://localhost"))
    if preview or local:   # prototype banner only for local previews, never on a normal build
        banner = ('<aside class="co co-warn" role="status"><p class="co-h">Prototype: not published</p>'
                  "<p>This page is a local draft. The checks run in your browser. "
                  + ("The email form talks to a local stub Worker: no email is sent." if EMAIL_ON else "Emailing the report is switched off.")
                  + "</p></aside>")
    sent = ""
    if ENDPOINT:
        sent += (" To read the MTA-STS policy file, which browsers cannot fetch, the domain you typed is also sent to a Tenant Recipes Cloudflare Worker "
                 "that fetches that public file for you. It is not stored.")
    if EMAIL_ON:
        sent += " If you fill in “Email me this report” and submit it, your email address and the result are sent to the same Worker."
    privacy = ('<aside class="co co-info" id="privacy"><p class="co-h">' + T.icon("shield") + "What leaves your browser</p>"
               "<p>The check runs in your browser. It asks Cloudflare's public DNS resolver (Google Public DNS as fallback) and "
               "Microsoft's public sign-in discovery endpoint about the domain you type."
               + ("" if sent else " Nothing is sent to Tenant Recipes.") + sent
               + ' See the <a href="' + rel + 'privacy.html">privacy policy</a>. Check domains you own or administer.</p></aside>')
    form = (
        '<form id="sc-form" class="ap-form mdc-form" novalidate>'
        '<label for="sc-domain"><strong>Domain</strong></label>'
        '<div class="mdc-row"><input id="sc-domain" name="domain" type="text" inputmode="url" autocomplete="off" spellcheck="false" '
        'placeholder="contoso.com" required> <button type="submit" class="btn p">Run check</button></div>'
        '<details class="sc-adv"><summary>Advanced: check your own DKIM selectors</summary>'
        '<label for="sc-selectors">DKIM selectors (comma-separated, up to 5)</label>'
        '<input id="sc-selectors" name="selectors" type="text" autocomplete="off" spellcheck="false" placeholder="selector1, google, k1">'
        '<p class="fine">DKIM selectors cannot be discovered from DNS, so enter the ones your mail provider uses (visible in the DKIM-Signature header, field s=). Each is looked up as selector._domainkey.your-domain.</p></details>'
        '<p class="fine">Only public records are read. No mail is sent to the domain and no server is probed.</p>'
        '</form>'
        '<p class="sc-err" id="sc-error" role="alert" hidden></p>'
        '<div id="sc-out" class="mdc-out" tabindex="-1" aria-live="polite"></div>'
    )
    # Shown only while the Worker reports stub:true on /api/report-status (see initMail in security-check.js). Disappears by itself when real sending exists.
    stub = '<p class="fine sc-stub" id="sc-stub" hidden><strong>Stub:</strong> the email service is not connected yet. Submitting validates the form but no email is sent.</p>'
    mail = "" if not EMAIL_ON else (
        '<section id="sc-mail" class="sc-mail" hidden aria-labelledby="sc-mail-h">'
        '<h2 id="sc-mail-h">Email me this report</h2>'
        + stub +
        '<form id="sc-mail-form" novalidate>'
        '<label for="sc-email">Your email address</label>'
        '<input id="sc-email" name="email" type="email" autocomplete="email" required placeholder="you@company.com">'
        '<div class="sc-hp" aria-hidden="true"><label for="sc-website">Website</label><input id="sc-website" name="website" type="text" tabindex="-1" autocomplete="off"></div>'
        '<div id="sc-turnstile" class="sc-turnstile"></div>'
        '<label class="sc-check"><input id="sc-newsletter" name="newsletter" type="checkbox"> '
        'Yes, also send me the weekly Tenant Recipes newsletter (optional). You can unsubscribe at any time.</label>'
        '<p class="fine">We email you a confirmation link first. The report is sent only after you confirm. '
        'The newsletter is optional and never required to get the report. Your address is used to send the report and, '
        'only if you tick the box and confirm, the newsletter. See the <a href="' + rel + 'privacy.html">privacy policy</a>.</p>'
        '<button type="submit" class="btn p">Send confirmation email</button>'
        '<p id="sc-mail-status" class="sc-status" role="status" aria-live="polite"></p>'
        '</form></section>'
    )
    how = (
        '<section id="how"><h2>How the grade works</h2>'
        "<p>The score uses Tenant Recipes' own weights: DMARC 30, SPF 25, DKIM 20, MTA-STS 7, MX 6, TLS-RPT 4, CAA 4 and DNSSEC 4. "
        "A is 90 or more, B 75, C 60, D 40. Checks that don't apply (for example MTA-STS on a domain with a null MX) score full points. "
        "Microsoft 365 records (Autodiscover, Intune enrollment, Teams) and Entra tenant discovery are shown for information and do not change the grade, "
        "because a domain does not need them unless it uses those services.</p>"
        "<ul><li>DKIM is checked only for the Microsoft 365 selectors selector1 and selector2. An empty key (p=) counts as not published.</li>"
        "<li>The MTA-STS policy file is read by a small Worker, because policy hosts do not allow browsers to read them. It fetches only https://mta-sts.&lt;your domain&gt;/.well-known/mta-sts.txt, follows no redirects and refuses non-public addresses. If the policy file cannot be read through the Worker, the result links to the file instead.</li>"
        "<li>Certificate expiry is not checked: a browser cannot read the certificate a server presents, and certificate-transparency logs show issued certificates, not the one in use.</li>"
        "<li>Entra discovery shows whether the domain is registered in a tenant and its public tenant ID. It does not show users, settings or whether sign-in is federated.</li></ul>"
        '<p>For a deeper look at mail records only, use the <a href="' + rel + 'tools/mail-dns-checker.html">Mail DNS checker</a>.</p></section>'
    )
    more = (
        '<section id="more-checks" class="sc-next"><h2>More checks</h2><ul>'
        '<li><a href="' + rel + 'tools/website-security-check/">Website security headers &amp; TLS check</a>: HSTS, CSP, cookies and the http to https redirect of your public website.</li>'
        '<li><a href="' + rel + 'tools/conditional-access-check/">Conditional Access policy check</a>: paste Entra ID CA policy JSON to check break-glass exclusions, lockout risks and baseline coverage in your browser.</li>'
        '<li><a href="' + rel + 'tools/m365-self-assessment/">Microsoft 365 security self-assessment</a>: 31 questions on identity, devices, email, data and logging, with a prioritised action list. Runs in your browser.</li>'
        '<li><a href="' + rel + 'ai/readiness-check/">Enterprise AI readiness check</a>: interactive governance checklist covering AI tools, data, identity, DLP and service approval. Runs in your browser.</li></ul></section>'
    )
    attrs = f' data-rel="{rel}" data-endpoint="{E(ENDPOINT)}" data-sitekey="{E(SITEKEY)}"' + (' data-email="1"' if EMAIL_ON else "")
    return (
        T.page_hero(rel, T.crumbs_dark(rel, PATH, [("Home", rel + "index.html"), ("Tools", rel + "tools/index.html"), ("Security check", None)]),
                    f'{T.icon("target")}Automated check', TITLE, E(LEAD),
                    T.chip("shield", "Public records only") + T.chip("list", "Report with fixes") + T.chip("layers", "Download as HTML or PDF"),
                    kind="page")
        + '<main class="wrap pg"><article class="doc ap sc-page">'
        + banner + '<p class="fine">This is an automated check of public records. It is not a full security review.</p>'
        + privacy + form + mail + how + more
        + f'<script src="{rel}assets/security-check.js"{attrs} defer></script>'
        + '</article></main>'
    )


def build(page, fmt_date, SITE_NAME, preview=False):
    pages = [page(PATH, f"{TITLE}: SPF, DKIM, DMARC, MTA-STS, Intune and Entra | {SITE_NAME}", DESC,
                  lambda rel: body(rel, fmt_date, preview=preview))]
    print(f"Security check (prototype): {len(pages)} page")
    return pages


def search_docs():
    return [{"t": TITLE, "k": "Tool", "c": "Security", "u": PATH, "s": DESC,
             "x": "domain check security check spf dkim dmarc mta-sts tls-rpt bimi caa dnssec autodiscover intune enrollment entra tenant report"}]
