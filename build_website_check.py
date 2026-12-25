"""Website security headers & TLS check (/tools/website-security-check/). DRAFT 2026-12-14, not published.

A small Worker (draft/report-email: src/webcheck.js) requests the public start page of the domain the visitor types and returns an allowlist of
response metadata; assets/website-check.js judges it. Without REPORT_ENDPOINT the page shows an information row instead of a working form.
"""
from html import escape as E
import build_trust as T
import build_report_common as RC

PATH = "tools/website-security-check/index.html"
PUBLISHED = "2026-12-14"
VERIFIED = "2026-12-14"
TITLE = "Website security headers & TLS check"
LEAD = ("Enter a domain and get a graded report on how its public start page is protected: HTTPS and the http to https redirect, HSTS, "
        "Content-Security-Policy, clickjacking protection, X-Content-Type-Options, Referrer-Policy, Permissions-Policy, cookie flags and "
        "software disclosure. Every finding has an explanation, a fix and a guide link. Download the report as HTML or save it as a PDF from your browser.")
DESC = ("Free automated check of a website's security headers: HTTPS redirect, HSTS, CSP, X-Frame-Options, X-Content-Type-Options, "
        "Referrer-Policy, Permissions-Policy and cookie flags. Graded report with fixes and guide links.")


def body(rel, fmt_date, preview=False):
    if RC.ENDPOINT:
        sent = ("The domain you type is sent to a Tenant Recipes Cloudflare Worker. The Worker requests the public start page of that domain (one HTTPS request, "
                "at most three redirects inside the same domain, and one plain-http request that is not followed) and returns only selected response headers and cookie "
                "flags. It never reads the page content or cookie values, and nothing is stored." )
    else:
        sent = ""
    if RC.EMAIL_ON:
        sent += " If you fill in “Email me this report” and submit it, your email address and the result are sent to the same Worker."
    privacy = ('<aside class="co co-info" id="privacy"><p class="co-h">' + T.icon("shield") + "What leaves your browser</p>"
               "<p>" + (sent if sent else "Nothing is sent from this page until the check service is connected.") +
               " The server of the checked domain will see one request from Cloudflare with the user agent TenantRecipes-website-check. "
               "Check domains you own or administer. See the <a href=\"" + rel + "privacy.html\">privacy policy</a>.</p></aside>")
    info = ""
    if not RC.ENDPOINT:
        info = ('<aside class="co co-warn" role="note" id="sc-noworker"><p class="co-h">Check service not connected</p>'
                "<p>Browsers cannot read another website's response headers, so this check needs a small Tenant Recipes Worker, which is not connected on this page yet. "
                'Until then, an external scanner such as <a href="' + rel + 'tools/securityheaders.html">Security Headers</a> gives a similar view.</p></aside>')
    dis = "" if RC.ENDPOINT else " disabled"
    form = (
        '<form id="sc-form" class="ap-form mdc-form" novalidate>'
        '<label for="sc-domain"><strong>Domain</strong></label>'
        '<div class="mdc-row"><input id="sc-domain" name="domain" type="text" inputmode="url" autocomplete="off" spellcheck="false" placeholder="contoso.com" required' + dis + '> '
        '<button type="submit" class="btn p"' + dis + '>Run check</button></div>'
        '<p class="fine">Only the public start page is requested, once, from Cloudflare&#x27;s network. No login, no scanning of other paths, no ports other than 80 and 443.</p>'
        '</form>'
        '<p class="sc-err" id="sc-error" role="alert" hidden></p>'
        '<div id="sc-out" class="mdc-out" tabindex="-1" aria-live="polite"></div>'
    )
    how = (
        '<section id="how"><h2>How the grade works</h2>'
        "<p>The score uses Tenant Recipes' own weights: HSTS 20, Content-Security-Policy 20, HTTPS 12, http redirect 10, cookies 10, "
        "X-Frame-Options or frame-ancestors 6, X-Content-Type-Options 6, Referrer-Policy 6, software disclosure 6 and Permissions-Policy 4. "
        "A is 90 or more, B 75, C 60, D 40. It is not the grade of any other scanner and not a certification.</p>"
        "<ul><li>Each header is judged against its specification and current browser behaviour: for example HSTS needs a max-age of at least one year to count as good, "
        "and a CSP that allows 'unsafe-inline' scripts without a nonce or hash only gets partial credit.</li>"
        "<li>The check sees one response: the start page, after redirects inside the same domain. Other pages, APIs and subdomains can send different headers.</li>"
        "<li>A policy delivered in a &lt;meta&gt; tag is not seen, because the page content is never read.</li>"
        "<li>Certificate expiry, issuer, TLS versions and cipher suites cannot be read from a Worker or a browser, so they are not graded. A dedicated TLS tester covers them.</li>"
        "<li>If the site sits behind a CDN or bot filter, the answer to a data-centre request can differ from what visitors get.</li></ul>"
        '<p>Related: the <a href="' + rel + 'tools/security-check/">domain email and Microsoft 365 check</a> (SPF, DKIM, DMARC, DNS) and the '
        '<a href="' + rel + 'tools/m365-self-assessment/">Microsoft 365 security self-assessment</a>, the '
        '<a href="' + rel + 'tools/conditional-access-check/">Conditional Access policy check</a>, and the <a href="' + rel + 'ai/readiness-check/">Enterprise AI readiness check</a>. Background: <a href="' + rel + 'guides/secure-your-website.html">Secure your website</a>.</p></section>'
    )
    attrs = f' data-rel="{rel}" data-endpoint="{E(RC.ENDPOINT)}" data-sitekey="{E(RC.SITEKEY)}"' + (' data-email="1"' if RC.EMAIL_ON else "")
    return (
        T.page_hero(rel, T.crumbs_dark(rel, PATH, [("Home", rel + "index.html"), ("Tools", rel + "tools/index.html"), ("Website security check", None)]),
                    f'{T.icon("target")}Automated check', TITLE, E(LEAD),
                    T.chip("shield", "Public start page only") + T.chip("list", "Report with fixes") + T.chip("layers", "Download as HTML or PDF"),
                    kind="page")
        + '<main class="wrap pg"><article class="doc ap sc-page">'
        + RC.banner(preview) + '<p class="fine">This is an automated check of one public start page. It is not a full security review.</p>'
        + info + privacy + form + RC.mail_html(rel) + how
        + f'<script src="{rel}assets/report-ui.js" defer></script><script src="{rel}assets/website-check.js"{attrs} defer></script>'
        + '</article></main>'
    )


def build(page, fmt_date, SITE_NAME, preview=False):
    pages = [page(PATH, f"{TITLE}: HSTS, CSP, cookies and HTTPS redirect | {SITE_NAME}", DESC, lambda rel: body(rel, fmt_date, preview=preview))]
    print(f"Website security check (draft): {len(pages)} page")
    return pages


def search_docs():
    return [{"t": TITLE, "k": "Tool", "c": "Security", "u": PATH, "s": DESC,
             "x": "website security headers hsts csp content security policy x-frame-options x-content-type-options referrer-policy permissions-policy cookies https redirect tls report"}]
