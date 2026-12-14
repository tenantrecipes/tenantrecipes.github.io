"""Shared pieces for the interactive report tools (draft 2026-12-14): feature flags and the optional "Email me this report" block."""
from html import escape as E
import site_config as C

ENDPOINT = (getattr(C, "REPORT_ENDPOINT", "") or "").strip().rstrip("/")
SITEKEY = (getattr(C, "REPORT_SITEKEY", "") or "").strip()
EMAIL_ON = bool(getattr(C, "REPORT_EMAIL_ENABLED", False)) and bool(ENDPOINT)   # same feature flag as /tools/security-check/
LOCAL = ENDPOINT.startswith(("http://127.", "http://localhost"))


def mail_html(rel):
    """The e-mail form block; empty string unless REPORT_EMAIL_ENABLED (and a Worker endpoint) is set."""
    if not EMAIL_ON:
        return ""
    stub = '<p class="fine sc-stub" id="sc-stub" hidden><strong>Stub:</strong> the email service is not connected yet. Submitting validates the form but no email is sent.</p>'
    return (
        '<section id="sc-mail" class="sc-mail" hidden aria-labelledby="sc-mail-h">'
        '<h2 id="sc-mail-h">Email me this report</h2>' + stub +
        '<form id="sc-mail-form" novalidate>'
        '<label for="sc-email">Your email address</label>'
        '<input id="sc-email" name="email" type="email" autocomplete="email" required placeholder="you@company.com">'
        '<div class="sc-hp" aria-hidden="true"><label for="sc-website">Website</label><input id="sc-website" name="website" type="text" tabindex="-1" autocomplete="off"></div>'
        '<div id="sc-turnstile" class="sc-turnstile"></div>'
        '<label class="sc-check"><input id="sc-newsletter" name="newsletter" type="checkbox"> '
        'Yes, also send me the weekly Tenant Recipes newsletter (optional). You can unsubscribe at any time.</label>'
        '<p class="fine">We email you a confirmation link first. The report is sent only after you confirm. '
        'The newsletter is optional and never required to get the report. See the <a href="' + rel + 'privacy.html">privacy policy</a>.</p>'
        '<button type="submit" class="btn p">Send confirmation email</button>'
        '<p id="sc-mail-status" class="sc-status" role="status" aria-live="polite"></p>'
        '</form></section>'
    )


def banner(preview=False):
    if not (preview or LOCAL):
        return ""
    return ('<aside class="co co-warn" role="status"><p class="co-h">Prototype: not published</p><p>This page is a local draft. '
            + ("The email form talks to a local stub Worker: no email is sent." if EMAIL_ON else "Emailing the report is switched off.") + "</p></aside>")
