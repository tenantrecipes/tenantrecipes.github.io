"""Post-build step (draft 2026-12-16): adds "Download as PDF" and "Email me the PDF" to every guide page and the four
interactive checks. Runs after build_site.py and before tools/security_meta.py (so the CSP meta is computed afterwards)
and re-applies the ?v= cache-busting hash to the new script.

Flags in site_config.py:  PDF_EXPORT_ENABLED (default True) and PDF_EMAIL_MODE ("soon" | "on" | "off", default "soon").
"soon" shows the form disabled with a "Coming soon" note; "off" hides the form; "on" lets the form submit to the Worker.

Draft 2026-12-26 (draft/tool-signup): on the interactive checks, while the e-mail form is in "soon" mode, the disabled
"Email me the PDF - Coming soon" form is replaced by a working Weekly Brief signup (same Buttondown embed form as the
footer and newsletter page). Each signup is tagged with metadata__source = "pdf-<tool slug>", e.g. "pdf-tool-conditional-access-check".
Guides keep the current block (they already have their own Weekly Brief forms). The Mail DNS checker already has its own
Weekly Brief form directly above the PDF block, so there the disabled form is removed instead of adding a second signup. TOOL_SIGNUP_ENABLED = False in site_config.py
restores the old disabled form on the tools."""
import hashlib, html, os, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import site_config as C

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIST = pathlib.Path(os.environ["TR_DIST"]).resolve() if os.environ.get("TR_DIST") else ROOT / "dist"
ENABLED = bool(getattr(C, "PDF_EXPORT_ENABLED", True))
MODE = (os.environ.get("TR_PDF_EMAIL_MODE") or getattr(C, "PDF_EMAIL_MODE", "soon")).strip().lower()
if MODE not in ("soon", "on", "off"):
    sys.exit(f"add_pdf_export: PDF_EMAIL_MODE must be soon, on or off, not {MODE!r}")
ENDPOINT = (getattr(C, "REPORT_ENDPOINT", "") or "").strip().rstrip("/")
TOOLS = ["tools/security-check/index.html", "tools/website-security-check/index.html",
         "tools/m365-self-assessment/index.html", "tools/conditional-access-check/index.html", "tools/mail-dns-checker.html"]
E = html.escape
TOOL_SIGNUP = bool(getattr(C, "TOOL_SIGNUP_ENABLED", True))
BD_USER = (getattr(C, "BUTTONDOWN_USERNAME", "") or "").strip()

def tool_slug(t):
    """tools/conditional-access-check/index.html -> tool-conditional-access-check; tools/mail-dns-checker.html -> tool-mail-dns-checker"""
    parts = pathlib.PurePosixPath(t).parts
    name = parts[-2] if parts[-1] == "index.html" else pathlib.PurePosixPath(t).stem
    return "tool-" + name

def source_for(f):
    relp = f.relative_to(DIST).as_posix()
    return "pdf-" + tool_slug(relp) if relp in TOOLS else ""

def targets():
    out = []
    for f in sorted((DIST / "guides").glob("*.html")):
        if f.name != "index.html":
            out.append((f, "guide"))
    for t in TOOLS:
        f = DIST / t
        if not f.exists():
            sys.exit(f"add_pdf_export: missing {t}")
        out.append((f, "tool"))
    return out

def signup_block(rel, source):
    """Working Weekly Brief signup (Buttondown embed, same endpoint and fields as the footer form)."""
    return (
        '<div class="tr-pdf-nl">'
        '<p class="tr-pdf-nl-k">Weekly Brief · Free · Every Thursday</p>'
        '<h3 id="tr-pdf-nl-h">Keep your tenant up to date</h3>'
        '<p class="fine">Get the Tenant Recipes Weekly Brief: Microsoft 365 changes, security updates and one tip to try in your tenant, '
        'once a week. Subscribing is optional. You can always download or print your results as a PDF with “Download as PDF”.</p>'
        f'<form class="bd-form tr-pdf-nl-f" action="https://buttondown.com/api/emails/embed-subscribe/{E(BD_USER)}" method="post" target="_blank" aria-labelledby="tr-pdf-nl-h">'
        f'<label class="sr" for="tr-pdf-nl-email">Email address</label>'
        '<input id="tr-pdf-nl-email" type="email" name="email" required autocomplete="email" placeholder="you@company.com">'
        '<input type="hidden" name="embed" value="1">'
        f'<input type="hidden" name="metadata__source" value="{E(source)}">'
        '<button class="btn p" type="submit">Subscribe</button></form>'
        f'<p class="fine">Free. Unsubscribe anytime. See the <a href="{rel}privacy.html">privacy policy</a> and '
        f'<a href="{rel}newsletter-sample.html">a sample issue</a>.</p>'
        '</div>')

def mail_block(rel, kind):
    if MODE == "off":
        return ""
    soon = MODE == "soon"
    dis = " disabled" if soon else ""
    what = "report" if kind == "tool" else "guide"
    badge = '<span class="tr-pdf-soon">Coming soon</span>' if soon else ""
    note = ('<p class="fine">Emailing the PDF is not available yet. Use <strong>Download as PDF</strong> in the meantime.</p>' if soon else
            '<p class="fine">We email you a confirmation link first. The PDF is sent only after you confirm.</p>')
    return (
        f'<div class="tr-pdf-mail{" tr-pdf-mail-soon" if soon else ""}">'
        f'<h3 id="tr-pdf-mail-h">Email me the PDF {badge}</h3>{note}'
        f'<form id="tr-pdf-mail" aria-labelledby="tr-pdf-mail-h" novalidate>'
        f'<label for="tr-pdf-email">Your email address</label>'
        f'<input id="tr-pdf-email" name="email" type="email" autocomplete="email" placeholder="you@company.com"{dis}>'
        '<div class="tr-pdf-hp" aria-hidden="true"><label for="tr-pdf-website">Website</label><input id="tr-pdf-website" name="website" type="text" tabindex="-1" autocomplete="off"></div>'
        f'<label class="tr-pdf-check"><input name="send" type="checkbox"{dis}> Send me this {what} by email</label>'
        f'<label class="tr-pdf-check"><input name="newsletter" type="checkbox"{dis}> Also subscribe me to the Weekly Brief newsletter (optional)</label>'
        f'<p class="fine">The newsletter is optional and never required to get the PDF by email. We use your address only to send what you asked for. '
        f'See the <a href="{rel}privacy.html">privacy policy</a>.</p>'
        f'<button type="submit" class="btn p"{dis}>Send me the PDF</button>'
        '<p id="tr-pdf-mail-status" class="tr-pdf-status" role="status" aria-live="polite"></p>'
        '</form></div>')

def block(rel, kind, title, canon, source=""):
    """source: tag for the Weekly Brief signup; None = no right-hand block at all (page already has a signup above)."""
    lead = ("Save this page as a PDF with the Tenant Recipes layout." if kind == "guide" else
            "Save your results as a PDF with the Tenant Recipes layout. Run the check first.")
    return (
        f'<section class="tr-pdf wrap" id="tr-pdf" data-kind="{kind}" data-email-mode="{MODE}" data-endpoint="{E(ENDPOINT)}" aria-labelledby="tr-pdf-h">'
        f'<div class="tr-pdf-in"><div class="tr-pdf-dl"><h2 id="tr-pdf-h">Download as PDF</h2><p class="fine">{lead} '
        'The button opens your browser print dialog: choose <strong>Save as PDF</strong> as the destination. The PDF is made in your browser; nothing is uploaded.</p>'
        '<button type="button" class="btn p" id="tr-pdf-btn">Download as PDF</button>'
        '<p id="tr-pdf-status" class="tr-pdf-status" role="status" aria-live="polite"></p></div>'
        + (signup_block(rel, source) if source else ("" if source is None else mail_block(rel, kind))) + '</div></section>')

def print_head(rel, kind, title, canon):
    k = "Guide" if kind == "guide" else "Check report"
    return (f'<div class="tr-pdfh" aria-hidden="true"><img src="{rel}assets/mark-128.png" alt="" width="44" height="44">'
            f'<div class="tr-pdfh-b"><p class="tr-pdfh-w">Tenant <b>Recipes</b></p><p class="tr-pdfh-t">{E(title)}</p></div>'
            f'<div class="tr-pdfh-m"><p>{k}</p><p class="tr-pdfh-date"></p></div></div>')

def main():
    if not ENABLED:
        print("add_pdf_export: PDF_EXPORT_ENABLED is False, nothing added"); return
    js = DIST / "assets" / "pdf-export.js"
    ver = hashlib.sha256(js.read_bytes()).hexdigest()[:10]
    n = 0
    for f, kind in targets():
        t = f.read_text()
        if 'id="tr-pdf"' in t:
            continue
        depth = len(f.relative_to(DIST).parts) - 1
        rel = "../" * depth
        m = re.search(r"<title>(.*?)</title>", t, re.S)
        title = html.unescape(m.group(1)).split(" | ")[0].strip() if m else "Tenant Recipes"
        c = re.search(r'<link rel="canonical" href="([^"]+)"', t)
        canon = c.group(1).replace("https://", "") if c else "tenantrecipes.com"
        t2, k = re.subn(r"(<body[^>]*>)", lambda mm: mm.group(1) + print_head(rel, kind, title, canon), t, count=1)
        if not k:
            sys.exit(f"add_pdf_export: no <body> in {f}")
        live = kind == "tool" and MODE == "soon" and TOOL_SIGNUP and BD_USER and BD_USER != "BUTTONDOWN_USERNAME"
        # A tool page that already has its own Weekly Brief form right above the PDF block (Mail DNS checker) gets no second
        # form: the disabled "Coming soon" form is simply removed there, so the PDF block is shown on its own.
        dup = live and 'id="newsletter"' in t
        src = None if dup else (source_for(f) if live else "")
        b = block(rel, kind, title, canon, src)
        i = t2.find('<footer class="sf"')
        if i < 0:
            sys.exit(f"add_pdf_export: no footer in {f}")
        t2 = t2[:i] + b + "\n" + t2[i:]
        t2 = t2.replace("</body>", f'<script src="{rel}assets/pdf-export.js?v={ver}" defer></script>\n</body>', 1)
        t2 = t2.replace("<body", '<body class="tr-pdf-page"', 1) if not re.search(r"<body[^>]*class=", t2) else re.sub(r'(<body[^>]*class=")', r"\1tr-pdf-page ", t2, count=1)
        f.write_text(t2)
        n += 1
    print(f"add_pdf_export: PDF block added to {n} pages (email mode: {MODE}, tool signup: {'on' if TOOL_SIGNUP else 'off'})")

if __name__ == "__main__":
    main()
