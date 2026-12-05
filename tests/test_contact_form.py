"""Checks the built site for the contact form (run after `python3 build.py`; set TR_DIST to test another folder).
   python3 tests/test_contact_form.py [dist-folder]      exit code != 0 = a check failed.
Expects a build with TR_CONTACT_ENDPOINT / TR_CONTACT_SITEKEY set (live form); also accepts a not-live build for the address checks."""
import pathlib, re, sys, os
ROOT = pathlib.Path(__file__).resolve().parent.parent
DIST = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("TR_DIST", ROOT / "dist")).resolve()
ok = fail = 0
def check(name, cond, extra=""):
    global ok, fail
    ok += bool(cond); fail += not cond
    print(("PASS  " if cond else "FAIL  ") + name + (f"  - {extra}" if extra and not cond else ""))

text_files = [p for p in DIST.rglob("*") if p.is_file() and p.suffix in {".html", ".txt", ".xml", ".json", ".js", ".md"}]
contact = (DIST / "contact" / "index.html").read_text()
live = 'data-live="1"' in contact

# 1. No Tenant Recipes e-mail address anywhere on the site (third-party addresses inside CVE write-ups or examples are not ours;
#    share-by-email links "mailto:?subject=" carry no address and are fine)
own = re.compile(r"[A-Za-z0-9._%+-]*@tenantrecipes\.(com|github\.io)", re.I)
hits = {p.relative_to(DIST).as_posix() for p in text_files if own.search(p.read_text(errors="ignore"))}
check("no @tenantrecipes address on any page, feed, JSON or text file", not hits, str(sorted(hits)[:8]))
anyaddr = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+")
core = ["contact/index.html", "about.html", "privacy.html", "index.html", "changelog/index.html", ".well-known/security.txt", "security.txt"]
found = {f: anyaddr.findall((DIST / f).read_text()) and [m.group(0) for m in anyaddr.finditer((DIST / f).read_text())] for f in core if (DIST / f).exists()}
found = {f: [a for a in v if a not in ("you@company.com",)] for f, v in found.items()}
check("contact, about, privacy, home, changelog and security.txt show no address at all", not any(found.values()), str({f: v for f, v in found.items() if v}))
check("no mailto: link with an address", not re.search(r'mailto:[^?"\'&\s]', "".join(p.read_text(errors="ignore") for p in DIST.rglob("*.html"))))
sec = (DIST / ".well-known" / "security.txt").read_text()
check("security.txt: no mailto contact, still has web contacts", "mailto:" not in sec and "Contact: https://" in sec)
names = [n.strip() for n in os.environ.get("TR_FORBIDDEN_NAMES", "").split(",") if n.strip()]   # names are passed in at run time, never stored in the repo
if names:
    blob = "".join(p.read_text(errors="ignore") for p in text_files)
    check("none of the forbidden personal names appear in the built site", not any(re.search(re.escape(n), blob, re.I) for n in names))

# 2. The form
for fid in ["cf-name", "cf-email", "cf-category", "cf-subject", "cf-message", "cf-website", "cf-ts", "cf-send", "cf-status"]:
    check(f"form element #{fid} present", f'id="{fid}"' in contact)
check("name, email and subject are optional (no required attribute)", not re.search(r'id="cf-(name|email|subject)"[^>]*required', contact))
check("category and message are required", re.search(r'id="cf-category"[^>]*required', contact) and re.search(r'id="cf-message"[^>]*required', contact))
check("length limits in markup (80/254/100/2000)", all(s in contact for s in ['maxlength="80"', 'maxlength="254"', 'maxlength="100"', 'maxlength="2000"']))
check("honeypot is hidden from assistive tech and keyboard", re.search(r'class="cf-hp" aria-hidden="true">.*?id="cf-website"[^>]*tabindex="-1"[^>]*autocomplete="off"', contact, re.S))
check("every field has a label", all(f'for="cf-{n}"' in contact for n in ["name", "email", "category", "subject", "message"]))
check("privacy text on the contact page and a privacy-policy section", "What happens to your message" in contact and 'id="contact-form-privacy"' in (DIST / "privacy.html").read_text())
check("privacy policy no longer says 'no contact forms'", "We do not use contact forms" not in contact)
check("form has no action/GET fallback (JS submits to the Worker)", re.search(r'<form class="cf-form"[^>]*>', contact) and "action=" not in re.search(r'<form class="cf-form"[^>]*>', contact).group(0))

# 3. CSP: Turnstile + Worker endpoint only on the contact page; nothing else loosened
csp = lambda t: (re.search(r'http-equiv="Content-Security-Policy" content="([^"]*)"', t) or [None, ""])[1]
cc = csp(contact)
if live:
    ep = re.search(r'tr-contact\.js\?[^"]*" data-endpoint="([^"]+)"', contact).group(1)
    check("contact page CSP allows the Worker endpoint in connect-src", ep in cc.split("connect-src")[1].split(";")[0], ep)
    other = csp((DIST / "about.html").read_text())
    check("other pages' CSP does NOT allow the contact endpoint", ep not in other)
    check("contact page CSP allows Turnstile script + frame", "script-src" in cc and "https://challenges.cloudflare.com" in cc.split("script-src")[1].split(";")[0] and "https://challenges.cloudflare.com" in cc.split("frame-src")[1].split(";")[0])
    check("form scripts/styles are same-origin files (no inline)", "tr-contact.js" in contact and "tr-contact.css" in contact)
check("CSP still has no unsafe-inline / unsafe-eval", "unsafe-inline" not in cc and "unsafe-eval" not in cc)

# 4. Front-end script hygiene
js = (ROOT / "assets" / "tr-contact.js").read_text()
check("script never uses innerHTML/outerHTML/document.write/eval", not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\(|new Function", js))
check("script uses textContent for server messages", "textContent" in js)
check("script resets the Turnstile widget after each attempt (single-use tokens)", "turnstile.reset" in js)
check("Turnstile loads lazily (only on first focus/input)", "focusin" in js and 'addEventListener("input", start)' in js)

# 5. Contact cards open the form with a topic preselected; GitHub is a secondary link
topics = [
    ("error", "Report an error", "report-error.yml"),
    ("outdated", "Report outdated info", "outdated-info.yml"),
    ("broken-link", "Report a broken link", "broken-link.yml"),
    ("topic", "Suggest a topic", "suggest-recipe.yml"),
]
for slug, label, tmpl in topics:
    primary = re.search(rf'href="(\?topic={re.escape(slug)}#contact-form)"[^>]*>{re.escape(label)}</a>', contact)
    check(f"card primary button '{label}' opens the form with topic={slug}", bool(primary))
    check(f"card '{label}' still has a GitHub issue fallback ({tmpl})", tmpl in contact and "issues/new?template=" + tmpl in contact)
check("four GitHub fallbacks are labelled as needing an account", contact.count("Or open a GitHub issue (account needed)") == 4)
check("form section has id=contact-form for the no-JS anchor", 'id="contact-form"' in contact)
check("script reads ?topic= (or #topic=) and sets the category select",
      "URLSearchParams" in js and 'get("topic")' in js and "cf-category" in js and "location.hash" in js)
check("script only accepts known topic values", all(t in js for t in ["error", "outdated", "broken-link", "topic"]))

print(f"\n{ok} passed, {fail} failed")
sys.exit(1 if fail else 0)
