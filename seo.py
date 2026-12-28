"""Shared SEO title and schema.org JSON-LD helpers (KISS: one place for all pages).

Every page's <title> optimization and primary schema.org JSON-LD block flows through this module,
so changes to structured data or title rules apply consistently across all 600+ pages on rebuild.
"""
import json
import re

_SEO_TITLE_MAX = 65
_SEO_STOP_END = {
    "a", "an", "the", "and", "or", "but", "for", "of", "to", "in", "on", "at", "by", "from",
    "with", "without", "as", "into", "onto", "over", "under", "via", "per", "vs", "is",
    "are", "was", "were", "be", "been", "can", "will", "may", "that", "this", "these",
    "those", "your", "its", "their", "our", "when", "where", "while", "after", "before",
    "about", "between", "through", "during", "across", "against", "within", "using",
}

# Interactive browser tools on the site -> schema.org WebApplication category.
WEB_APPS = {
    "tools/conditional-access-check/index.html": "SecurityApplication",
    "tools/security-check/index.html": "SecurityApplication",
    "tools/website-security-check/index.html": "SecurityApplication",
    "tools/m365-self-assessment/index.html": "SecurityApplication",
    "tools/copilot-readiness-check/index.html": "SecurityApplication",
    "tools/ai-tool-risk-triage/index.html": "BusinessApplication",
    "ai/readiness-check/index.html": "BusinessApplication",
    "tools/mail-dns-checker.html": "SecurityApplication",
    "tools/config-generator.html": "SecurityApplication",
    "tools/security-checker.html": "SecurityApplication",
    "tools/graph-permissions.html": "DeveloperApplication",
    "tools/azure-naming.html": "DeveloperApplication",
    "tools/json-diff.html": "DeveloperApplication",
    "tools/license-calculator.html": "BusinessApplication",
    "tools/json-formatter.html": "DeveloperApplication",
    "tools/jwt-decoder.html": "SecurityApplication",
    "tools/powershell-builder.html": "DeveloperApplication",
    "code/ca-policy-generator.html": "SecurityApplication",
}

# Section index and hub pages -> schema.org CollectionPage.
COLLECTION_PAGES = {
    "news/index.html",
    "tools/index.html",
    "policies/index.html",
    "recipes/index.html",
    "guides/index.html",
    "code/index.html",
    "ai/index.html",
    "links/index.html",
    "links/ai/index.html",
    "ignite/index.html",
    "roadmap/index.html",
    "changelog/index.html",
    "status/index.html",
    "security/index.html",
    "security/cloud.html",
    "security/endpoint.html",
    "security/network.html",
    "security/server.html",
    "security/services.html",
    "security/virtualization.html",
}

# Trust and utility pages -> specific schema.org WebPage subtypes.
SPECIAL_PAGES = {
    "about.html": "AboutPage",
    "methodology.html": "AboutPage",
    "contact/index.html": "ContactPage",
    "author/index.html": "ProfilePage",
    "search/index.html": "SearchResultsPage",
    "newsletter.html": "WebPage",
    "newsletter-sample.html": "WebPage",
    "privacy.html": "WebPage",
    "saved.html": "WebPage",
}


def jsonld_script(obj):
    """Serialize a schema.org dict/list into a CSP-safe JSON-LD <script> tag."""
    raw = json.dumps(obj, ensure_ascii=False).replace("</", "<\/")
    return '<script type="application/ld+json">' + raw + "</script>"


def _trim_title_words(text, limit):
    words, out = text.split(), []
    for w in words:
        if len(" ".join(out + [w])) > limit:
            break
        out.append(w)
    if not out:
        return text[:limit].rstrip(" -–—:,;(/")
    while len(out) > 2 and out[-1].lower().rstrip(":,;-–—") in _SEO_STOP_END:
        out.pop()
    trimmed = " ".join(out).rstrip(" -–—:,;(/")
    if trimmed.count("(") > trimmed.count(")"):
        trimmed = re.sub(r"\s*\([^)]*$", "", trimmed).rstrip(" -–—:,;/")
    return trimmed


def _compact_tool_use(text):
    """Shorten verbose category phrases so '<Tool> for <use>' stays under 65 chars instead of losing all context."""
    for old, new in (
        ("Microsoft 365 and Entra ID security testing", "M365 & Entra security"),
        ("Active Directory attack-path testing", "Active Directory security"),
        ("lateral movement in authorized tests", "lateral movement testing"),
        ("external attack-surface checks", "attack-surface checks"),
        ("authorized credential testing", "credential testing"),
        ("network pivoting in pentests", "network pivoting"),
        ("web application testing", "web app testing"),
        ("cloud security assessment", "cloud security"),
    ):
        if old in text:
            text = text.replace(old, new)
    return text


def seo_title(title, site_name, max_len=_SEO_TITLE_MAX):
    """Keep <title> concise (<=65 chars) while preserving keywords and avoiding ultra-short tool titles."""
    if len(title) <= max_len:
        return title
    brand_suffix = f" | {site_name}"
    if title.endswith(brand_suffix):
        base, suffix, max_b = title[:-len(brand_suffix)].strip(), brand_suffix, max_len - len(brand_suffix)
    else:
        base, suffix, max_b = title.strip(), "", max_len

    # Tool titles: keep '<Tool> for <use>' by stripping only ': usage and pitfalls' first.
    if re.search(r":\s*usage and pitfalls$", base):
        no_tail = re.sub(r":\s*usage and pitfalls$", "", base).strip()
        if len(no_tail) <= max_b:
            return no_tail + suffix
        compact = _compact_tool_use(no_tail)
        if len(compact) <= max_b:
            return compact + suffix
        return _trim_title_words(compact, max_b) + suffix
    if re.search(r":\s*usage,\s*examples and pitfalls$", base):
        no_tail = re.sub(r":\s*usage,\s*examples and pitfalls$", "", base).strip()
        if len(no_tail) + len(" — usage & pitfalls") <= max_b:
            return no_tail + " — usage & pitfalls" + suffix
        if len(no_tail) <= max_b:
            return no_tail + suffix

    cve_m = re.search(r"\bCVE-\d{4}-\d{4,7}\b", base)
    if cve_m:
        cve = cve_m.group(0)
        cve_tag = f" ({cve})"
        rest = re.sub(r"\s*\(?" + re.escape(cve) + r"\)?\s*", " ", base).strip(" -–—:,;")
        avail = max_b - len(cve_tag)
        if avail >= 12:
            if ": " in rest and 10 <= len(rest.split(": ", 1)[0]) <= avail:
                head_part, tail_words = rest.split(": ", 1)
                return _trim_title_words(f"{head_part.strip()}: {tail_words.strip()}", avail) + cve_tag + suffix
            return _trim_title_words(rest, avail) + cve_tag + suffix
    no_paren = re.sub(r"\s*\([^)]*\)\s*$", "", base).strip()
    if 18 <= len(no_paren) <= max_b:
        return no_paren + suffix
    for sep in (" – ", " — "):
        if sep in base:
            left = base.split(sep, 1)[0].strip()
            if 20 <= len(left) <= max_b:
                return left + suffix
    return _trim_title_words(base, max_b) + suffix


def page_jsonld(path, title, desc, og_type, *, site_url, site_name, url, author_url, image_url, published=None, modified=None):
    """Return the primary schema.org JSON-LD <script> block for a page."""
    if not site_url:
        return ""
    org = {
        "@type": "Organization",
        "name": site_name,
        "url": site_url + "/",
        "logo": {
            "@type": "ImageObject",
            "url": f"{site_url}/assets/icon-512.png",
            "width": 512,
            "height": 512,
        },
    }
    website_ref = {"@type": "WebSite", "name": site_name, "url": site_url + "/"}
    clean_name = title.split(" | ")[0]

    if path == "index.html":
        ld = {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": site_name,
            "url": site_url + "/",
            "description": desc,
            "inLanguage": "en",
            "publisher": org,
            "potentialAction": {
                "@type": "SearchAction",
                "target": f"{site_url}/search/?q={{search_term_string}}",
                "query-input": "required name=search_term_string",
            },
        }
    elif path in WEB_APPS:
        ld = {
            "@context": "https://schema.org",
            "@type": "WebApplication",
            "name": clean_name,
            "url": url,
            "description": desc,
            "applicationCategory": WEB_APPS[path],
            "operatingSystem": "Any",
            "browserRequirements": "Requires JavaScript",
            "isAccessibleForFree": True,
            "inLanguage": "en",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
            "publisher": org,
            "image": image_url,
        }
        if published:
            ld["datePublished"] = published
        if modified:
            ld["dateModified"] = modified
            ld.setdefault("datePublished", modified)
    elif og_type == "article":
        article_type = "NewsArticle" if path.startswith("news/") else "TechArticle"
        ld = {
            "@context": "https://schema.org",
            "@type": article_type,
            "headline": clean_name[:110],
            "description": desc,
            "url": url,
            "mainEntityOfPage": url,
            "inLanguage": "en",
            "author": {"@type": "Organization", "name": f"{site_name} editor", "url": author_url},
            "publisher": org,
            "image": image_url,
        }
        if published:
            ld["datePublished"] = published
        if modified:
            ld["dateModified"] = modified
            ld.setdefault("datePublished", modified)
    elif path in COLLECTION_PAGES:
        ld = {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": clean_name,
            "description": desc,
            "url": url,
            "inLanguage": "en",
            "isPartOf": website_ref,
            "publisher": org,
        }
        if modified:
            ld["dateModified"] = modified
    elif path in SPECIAL_PAGES:
        ld = {
            "@context": "https://schema.org",
            "@type": SPECIAL_PAGES[path],
            "name": clean_name,
            "description": desc,
            "url": url,
            "inLanguage": "en",
            "isPartOf": website_ref,
            "publisher": org,
        }
        if modified:
            ld["dateModified"] = modified
    else:
        return ""
    return jsonld_script(ld)
