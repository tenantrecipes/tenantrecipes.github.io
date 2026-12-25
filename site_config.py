# ======================================================================
#  Tenant Recipes: site settings. THIS IS THE ONLY FILE YOU NEED TO EDIT.
#  After a change, rebuild:  python3 build.py
# ======================================================================

# >>> CHANGE ME: your Buttondown username (the last part of https://buttondown.com/<username>).
#     While it is still "BUTTONDOWN_USERNAME", the signup form is shown but marked as not live.
BUTTONDOWN_USERNAME = "tenantrecipes"

# Public URL of the site, no trailing slash, no www. Production custom domain (GitHub Pages).
# Changing it updates canonical, sitemap, robots, RSS, og:, security.txt and newsletter links on the next build.
# Needed for absolute share-image URLs (LinkedIn/X previews), canonical links, sitemap and newsletter links.
SITE_URL = "https://tenantrecipes.com"

# No e-mail address is shown anywhere on the site. Visitors use the contact form on /contact/ (see CONTACT_ENDPOINT below),
# which is delivered by a Cloudflare Worker to a private mailbox that only the Worker knows. Keep both addresses "" so that
# no address appears on pages, in the privacy policy or in security.txt. (A non-empty value is shown as a mailto: link again.)
CONTACT_EMAIL = ""
SECURITY_EMAIL = ""

# Contact form (Cloudflare Worker "tr-contact", source in its own folder, see DEPLOY.md "Contact form").
# CONTACT_ENDPOINT: public URL of the Worker. CONTACT_SITEKEY: public Turnstile site key (the secret stays in the Worker).
# While CONTACT_SITEKEY is "" the form is shown but marked as not live and cannot be submitted.
# For local previews: TR_CONTACT_ENDPOINT / TR_CONTACT_SITEKEY override these (Cloudflare's test key is 1x00000000000000000000AA).
import os as _os
CONTACT_ENDPOINT = _os.environ.get("TR_CONTACT_ENDPOINT", "https://tr-contact.tenantrecipes.workers.dev")
CONTACT_SITEKEY = _os.environ.get("TR_CONTACT_SITEKEY", "0x4AAAAAAGhaC7M7R_3EtZQ-")

# Security check (/tools/security-check/), prototype. REPORT_ENDPOINT = public URL of the report Worker (source: m365ai-contact, branch draft/report-email).
# With an endpoint the page can read MTA-STS policy files through the Worker. REPORT_EMAIL_ENABLED is a feature flag: only when it is True does the page show
# "Email me this report" (form, Turnstile, double opt-in, optional newsletter box) and the privacy policy get the draft section about report emails.
# Both stay off until the mail route and the Buttondown key exist. Local preview: TR_REPORT_ENDPOINT, TR_REPORT_SITEKEY, TR_REPORT_EMAIL_ENABLED=1.
REPORT_ENDPOINT = _os.environ.get("TR_REPORT_ENDPOINT", "https://tr-contact.tenantrecipes.workers.dev")
REPORT_SITEKEY = _os.environ.get("TR_REPORT_SITEKEY", "")
REPORT_EMAIL_ENABLED = _os.environ.get("TR_REPORT_EMAIL_ENABLED", "") == "1"

# PDF export (draft 2026-12-16): "Download as PDF" on every guide and the four interactive checks (tools/add_pdf_export.py).
# PDF_EMAIL_MODE controls the "Email me the PDF" form: "soon" = shown disabled with a "Coming soon" note (email sending is off),
# "off" = form hidden, "on" = form submits to the report Worker (only once the Worker sends mail and the privacy text is approved).
PDF_EXPORT_ENABLED = True
PDF_EMAIL_MODE = "soon"

# Name of the person responsible for the site (shown in the privacy policy as data controller).
OWNER_NAME = "Tenant Recipes"
OWNER_COUNTRY = "Sweden"

# Where the site is hosted (named in the privacy policy). "Netlify" or "GitHub Pages".
HOSTING_PROVIDER = "GitHub Pages"

# Ad slots. False = NOTHING is rendered (no markup, no ad code). True = empty, labelled placeholders appear at the
# natural break points (homepage, after a recipe's intro and before related recipes, between guide phases, between
# the vulnerability watch and hardening on /security/). Ad network code is never added automatically; see README.md.
ADS_ENABLED = False

# Cookie-free, privacy-friendly page-view counting with GoatCounter (https://www.goatcounter.com).
# >>> CHANGE ME after signup: only the site code, i.e. "abc" from https://abc.goatcounter.com (lowercase, no URL).
#     While it is "", NOTHING is added to the pages and the privacy policy keeps saying "no analytics".
#     When set, every page loads the self-hosted assets/goatcounter.js (copy of gc.zgo.at/count.js) and the privacy policy describes GoatCounter. See DEPLOY.md.
GOATCOUNTER_CODE = "tenantrecipes"

# UTM parameters added to links in newsletter drafts.
UTM_SOURCE = "newsletter"
UTM_MEDIUM = "email"

SITE_NAME = "Tenant Recipes"
SITE_TAGLINE = "AI recipes for Microsoft 365 admins"
SITE_DESCRIPTION = ("Step-by-step playbooks for rolling out Microsoft 365 Copilot and AI agents safely: "
                    "Conditional Access, Intune, Purview and licensing, linked to Microsoft Learn.")

# Category display order (new categories are appended alphabetically).
CATEGORY_ORDER = [
    "Copilot rollout & governance",
    "Conditional Access for AI",
    "Intune & devices for AI",
    "Purview, DLP & data security for Copilot",
    "Identity & threat protection",
    "Agents & Copilot Studio governance",
    "Licensing & reporting",
    "Admin prompt templates",
]

# Public GitHub repo (secondary contact option, and security advisories). Brand account only. Primary contact is the form on /contact/.
GITHUB_REPO = "tenantrecipes/tenantrecipes.github.io"

# Pages whose last verification is older than this many days show a "due for re-check" notice.
REVERIFY_DAYS = 90

# Social profiles (brand accounts only). Shown in the footer; X handle is also used for the twitter:site meta tag.
X_HANDLE = "TenantRecipes"

# Optional site chat (Cloudflare Worker). Public site key only; the secret stays in the Worker.
CHAT_ENDPOINT = "https://tr-site-chat.tenantrecipes.workers.dev"
CHAT_SITEKEY = "0x4AAAAAAGPTvyEf3AhZCeXC"

# Optional article helpfulness feedback Worker (disabled until set).
FEEDBACK_ENDPOINT = "https://tr-contact.tenantrecipes.workers.dev"
