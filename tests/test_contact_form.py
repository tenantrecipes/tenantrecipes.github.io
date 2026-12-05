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

# 5. Topic chips replace the four cards; they set the category and stay in sync with ?topic=
chips = [
    ("error", "Content error"),
    ("outdated", "Outdated info"),
    ("broken-link", "Broken link"),
    ("topic", "Suggest a topic"),
    ("sponsorship", "Sponsorship or partnership"),
    ("security", "Security report"),
]
for slug, label in chips:
    pat = rf'<button[^>]*class="[^"]*cf-chip[^"]*"[^>]*data-topic="{re.escape(slug)}"[^>]*>{re.escape(label)}</button>'
    check(f"topic chip '{label}' is present with data-topic={slug}", re.search(pat, contact))
check("the four large topic cards are gone", "class=\"ct-g\"" not in contact and "class=\"ct-c\"" not in contact)
check("GitHub issue templates are no longer listed under cards", "issues/new?template=" not in contact)
check("form section has id=contact-form for the no-JS anchor", 'id="contact-form"' in contact)
check("script reads ?topic= (or #topic=) and sets the category select",
      "URLSearchParams" in js and 'get("topic")' in js and "cf-category" in js and "location.hash" in js)
check("script only accepts known topic values", all(s in js for s in ["error", "outdated", "broken-link", "topic", "sponsorship", "security", "other"]))
check("script syncs the chips with the topic select", "syncChips" in js and "cf-chip" in js)


# 6. Site-wide correction links go to the form; GitHub is a labelled secondary option
check("script reads ?page= and ?title= and only allows this site's hosts",
      'get("page")' in js and 'get("title")' in js and "tenantrecipes.com" in js and "pageTitle" in js)
check("form has a #cf-about placeholder for the prefilled page", 'id="cf-about"' in contact)
index = (DIST / "index.html").read_text()
check("footer 'Report an issue' opens the contact form",
      bool(re.search(r'href="[^"]*contact/index.html\?topic=error#contact-form">Report an issue</a>', index)))
check("footer 'Suggest a recipe' opens the contact form",
      bool(re.search(r'href="[^"]*contact/index.html\?topic=topic#contact-form">Suggest a recipe</a>', index)))
recipe = next((DIST / "recipes").glob("*.html"), None)
check("found a recipe page to check per-page links", recipe is not None, "no recipes/*.html")
if recipe:
    rec = recipe.read_text()
    enc_page = "page=" + re.escape("https://tenantrecipes.com/recipes/" + recipe.name).replace(r"\:", ":")
    # quote() will encode : / as well? quote(url, safe='') encodes everything except nothing - so : / become %3A %2F
    check("recipe 'Report an error on this page' opens the form with topic=error and a page= param",
          "contact/index.html?topic=error&amp;page=" in rec and "Report an error on this page" in rec)
    check("recipe 'Suggest an edit' opens the form with topic=outdated and a page= param",
          "contact/index.html?topic=outdated&amp;page=" in rec and "Suggest an edit" in rec)
    check("recipe page report/edit links are not GitHub issue URLs",
          "issues/new?template=report-error.yml" not in rec and "issues/new?template=outdated-info.yml" not in rec)

privacy = (DIST / "privacy.html").read_text()
check("privacy policy points rights requests at the contact form", "contact/index.html#contact-form" in privacy or "contact/index.html?" in privacy or 'contact/index.html#contact-form' in privacy)
# form_url() without topic is contact/index.html#contact-form
check("privacy policy labels GitHub as a secondary option that needs an account",
      "GitHub issue (account needed)" in privacy)
about = (DIST / "about.html").read_text()
check("about page 'GitHub issue ... for corrections and suggestions' is no longer the primary wording",
      "GitHub issue</a> for corrections and suggestions" not in about)
check("about page still offers a labelled GitHub fallback", "GitHub issue (account needed)" in about)
check("Prefer GitHub? on the contact page is a single labelled secondary line",
      contact.count("Prefer GitHub?") == 1 and "Open an issue (GitHub account needed)" in contact)
check("security reports section keeps id=security and points at the form",
      'id="security"' in contact and "?topic=security#contact-form" in contact
      and "security/advisories/new" in contact)
check("security.txt still points at /contact/#security",
      "https://tenantrecipes.com/contact/#security" in sec)
check("sponsorship section points at the form and keeps the no-sponsors note",
      'id="sponsorship"' in contact and "?topic=sponsorship#contact-form" in contact
      and "currently has no sponsors and no affiliate links" in contact)
check("intro does not invent a reply-time promise",
      "working days" not in contact and "Found an error, something outdated, or have an idea?" in contact)
check("What happens next is three short steps",
      "What happens next" in contact and len(re.findall(r"<li>", contact[contact.find("What happens next"):contact.find("Security reports")])) == 3)
check("about page has a Contact heading and a link to the contact page",
      "<h2>Contact</h2>" in about and "contact/index.html" in about)

def _link_texts(block):
    from html import unescape
    return [unescape(x) for x in re.findall(r"<a\b[^>]*>([^<]+)</a>", block)]

def _after(html, start_re):
    m = re.search(start_re, html)
    if not m:
        return ""
    i = m.end()
    j = html.find("</div>", i)
    return html[i:j] if j != -1 else html[i:]

nav_pages = [("home", index), ("about", about), ("contact", contact)]
if recipe:
    nav_pages.append(("recipe", rec))
for label, html in nav_pages:
    bar = _link_texts(_after(html, r'<div class="nv-l">'))
    menu = _link_texts(_after(html, r'<div class="nv-md" id="nv-menu"[^>]*>'))
    check(f"{label} desktop nav ends with About then Contact",
          len(bar) >= 2 and bar[-2:] == ["About", "Contact"], str(bar))
    check(f"{label} desktop nav does not include Links, What's new or Status",
          not any(x in bar for x in ("Links", "What's new", "Status")), str(bar))
    check(f"{label} mobile menu ends with About then Contact",
          len(menu) >= 2 and menu[-2:] == ["About", "Contact"], str(menu))
    check(f"{label} mobile menu still includes Links, What's new, Status and Newsletter",
          all(x in menu for x in ("Links", "What's new", "Status", "Newsletter")), str(menu))

# Primary correction controls in footers across the built site should not point at issues/new
primary_gh = []
for html in DIST.rglob("*.html"):
    txt = html.read_text(errors="ignore")
    if re.search(r'href="https://github.com/[^"]+/issues/new[^"]*">Report an issue</a>', txt):
        primary_gh.append(str(html.relative_to(DIST)))
    if re.search(r'href="https://github.com/[^"]+/issues/new[^"]*">Report an error on this page</a>', txt):
        primary_gh.append(str(html.relative_to(DIST)))
    if re.search(r'href="https://github.com/[^"]+/issues/new[^"]*">Suggest an edit</a>', txt):
        primary_gh.append(str(html.relative_to(DIST)))
    if re.search(r'href="https://github.com/[^"]+/issues/new[^"]*">Suggest a recipe</a>', txt):
        primary_gh.append(str(html.relative_to(DIST)))
check("no page uses GitHub as the primary Report/Suggest/Edit control", not primary_gh, str(primary_gh[:8]))

print(f"\n{ok} passed, {fail} failed")
sys.exit(1 if fail else 0)
