/* Tenant Recipes: website security headers & TLS check (draft 2026-12-14, prototype).
   The browser cannot read another site's response headers, so a small Tenant Recipes Cloudflare Worker requests the public start page
   of the domain you type and returns an allowlist of response metadata (selected headers, cookie flags, redirect facts; never the page
   content or cookie values). This file judges that metadata. Without the Worker the page only shows an information row. */
(function (root) {
  "use strict";
  var R = (typeof require !== "undefined" && typeof module !== "undefined") ? require("./report-ui.js") : root.TRReport;
  var L = {
    guide: { t: "Guide: Secure your website", u: "guides/secure-your-website.html" },
    headersTool: { t: "Tool: Security Headers (external scanner)", u: "tools/securityheaders.html" },
    testssl: { t: "Tool: testssl.sh (TLS configuration test)", u: "tools/testssl-sh.html" },
    domainCheck: { t: "Check: domain email and Microsoft 365 DNS", u: "tools/security-check/" },
    mdn_hsts: { t: "MDN: Strict-Transport-Security", u: "https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Strict-Transport-Security" },
    rfc6797: { t: "RFC 6797: HTTP Strict Transport Security", u: "https://www.rfc-editor.org/rfc/rfc6797.html" },
    preload: { t: "HSTS preload list requirements", u: "https://hstspreload.org/" },
    mdn_csp: { t: "MDN: Content Security Policy guide", u: "https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CSP" },
    csp3: { t: "W3C: Content Security Policy Level 3", u: "https://www.w3.org/TR/CSP3/" },
    mdn_xcto: { t: "MDN: X-Content-Type-Options", u: "https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/X-Content-Type-Options" },
    mdn_ref: { t: "MDN: Referrer-Policy", u: "https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Referrer-Policy" },
    mdn_perm: { t: "MDN: Permissions-Policy", u: "https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Permissions-Policy" },
    mdn_xfo: { t: "MDN: X-Frame-Options", u: "https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/X-Frame-Options" },
    mdn_cookies: { t: "MDN: Using HTTP cookies", u: "https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Cookies" },
    owasp: { t: "OWASP Secure Headers Project", u: "https://owasp.org/www-project-secure-headers/" },
    owaspCheat: { t: "OWASP HTTP Headers Cheat Sheet", u: "https://cheatsheetseries.owasp.org/cheatsheets/HTTP_Headers_Cheat_Sheet.html" }
  };
  var GROUPS = [["transport", "HTTPS and transport"], ["browser", "Browser protections (response headers)"], ["cookies", "Cookies and information leakage"]];
  var WEIGHTS = { https: 12, httpredirect: 10, hsts: 20, csp: 20, xcto: 6, referrer: 6, permissions: 4, xfo: 6, cookies: 10, leak: 6 };

  function normDomain(input) {
    var d = String(input || "").trim().toLowerCase();
    d = d.replace(/^[a-z]+:\/\//, "").replace(/^[^@\s]*@/, "").split(/[\/?#:\s]/)[0].replace(/\.$/, "");
    if (typeof URL !== "undefined" && /[^\x00-\x7f]/.test(d)) { try { d = new URL("http://" + d).hostname; } catch (e) { return null; } }
    if (d.length > 253 || !/^(?=.{1,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/.test(d)) return null;
    if (/\.(local|localhost|internal|lan|home|arpa|test|invalid|example|onion|corp|intranet|private)$/.test(d)) return null;
    if (/^\d+\.\d+\.\d+\.\d+$/.test(d)) return null;
    return d;
  }
  function mk(id, group, title, status, score, summary, o) {
    o = o || {};
    return { id: id, group: group, title: title, status: status, score: score, weight: WEIGHTS[id] || 0, summary: summary, details: o.details || [], records: o.records || [], fix: o.fix || "", links: o.links || [] };
  }
  function na(id, group, title, why) { var c = mk(id, group, title, "info", null, why); c.weight = 0; return c; }

  /* ---- parsers ---- */
  function parseHsts(v) {
    var out = { maxAge: null, includeSub: false, preload: false, invalid: false };
    String(v || "").split(";").forEach(function (part) {
      var p = part.trim(), i = p.indexOf("="), k = (i < 0 ? p : p.slice(0, i)).trim().toLowerCase(), val = i < 0 ? "" : p.slice(i + 1).trim().replace(/^"|"$/g, "");
      if (k === "max-age") { if (/^\d{1,12}$/.test(val) && out.maxAge === null) out.maxAge = Number(val); else out.invalid = true; }
      else if (k === "includesubdomains") out.includeSub = true;
      else if (k === "preload") out.preload = true;
    });
    if (out.maxAge === null) out.invalid = true;
    return out;
  }
  function parseCsp(v) {
    return String(v || "").split(",").map(function (pol) {
      var d = {};
      pol.split(";").forEach(function (part) {
        var t = part.trim().split(/\s+/); if (!t[0]) return;
        var name = t[0].toLowerCase(); if (!(name in d)) d[name] = t.slice(1);
      });
      return d;
    }).filter(function (d) { return Object.keys(d).length; });
  }
  function lc(a) { return a.map(function (x) { return x.toLowerCase(); }); }
  function analyseCsp(policies) {
    var a = { scriptControl: false, inline: false, evalOk: false, wildcard: false, frameAncestors: false, objectNone: false, baseUri: false, upgrade: false };
    var strictScript = false;
    policies.forEach(function (p) {
      var src = p["script-src"] || p["default-src"];
      if (p["frame-ancestors"]) a.frameAncestors = true;
      if (p["base-uri"]) a.baseUri = true;
      if (p["upgrade-insecure-requests"]) a.upgrade = true;
      var obj = p["object-src"] || p["default-src"];
      if (obj && lc(obj).indexOf("'none'") >= 0) a.objectNone = true;
      if (!src) return;
      a.scriptControl = true;
      var t = lc(src), dyn = t.indexOf("'strict-dynamic'") >= 0, nonce = t.some(function (x) { return /^'(nonce-|sha256-|sha384-|sha512-)/.test(x); });
      var inline = t.indexOf("'unsafe-inline'") >= 0 && !dyn && !nonce;
      var wild = !dyn && t.some(function (x) { return x === "*" || x === "https:" || x === "http:" || x === "data:" || x === "blob:" || /^https?:\/\/\*/.test(x); });
      var ev = t.indexOf("'unsafe-eval'") >= 0;
      if (!inline && !wild) strictScript = true;      /* one enforced policy with a strict script source is enough: policies combine as an intersection */
      if (inline) a.inline = true;
      if (wild) a.wildcard = true;
      if (ev) a.evalOk = true;
    });
    a.strict = strictScript;
    return a;
  }

  /* ---- individual judgements ---- */
  function chkHttps(s) {
    var h = s.https || {};
    var links = [L.guide, L.testssl, L.rfc6797];
    if (h.ok) {
      var st = h.status;
      var ok = st >= 200 && st < 400;
      var c = mk("https", "transport", "HTTPS reachable with a valid certificate", ok ? "ok" : "warn", ok ? 1 : 0.5,
        "The start page answered over HTTPS from Cloudflare's network (HTTP " + st + (h.finalHost ? ", host " + h.finalHost : "") + "). A certificate chain that Cloudflare's network accepts was presented.",
        { links: links });
      if (!ok) { c.details.push("A " + st + " answer can be a login wall, a bot filter or an error page. Headers on such responses can differ from those on real pages, so treat the header results below with care."); c.fix = "Make sure the public start page answers 200 for ordinary visitors, then run the check again."; }
      if (h.hops && h.hops.length > 1) c.details.push("Redirect path: " + h.hops.map(function (x) { return x.host + " (" + x.status + ")"; }).join(" → ") + ".");
      return c;
    }
    var why = { "unreachable": "no HTTPS answer was received (connection refused, timeout, or a TLS/certificate error that stopped the connection)", "not-public-or-missing": "the name does not resolve to a public address",
      "redirect-left-domain": "the start page redirects to a different domain" + (h.leftHost ? " (" + h.leftHost + ")" : "") + ", which this check does not follow", "too-many-redirects": "the redirect chain is longer than 3 hops",
      "hop-not-public": "a redirect points to a host that does not resolve to a public address", "redirect-without-location": "a redirect had no target" }[h.error] || "no usable answer";
    var c2 = mk("https", "transport", "HTTPS reachable with a valid certificate", h.error === "redirect-left-domain" ? "info" : "fail", h.error === "redirect-left-domain" ? null : 0, "The start page could not be assessed: " + why + ".", { links: links });
    if (h.error === "redirect-left-domain") { c2.weight = 0; c2.details.push("Run the check again with the domain that actually serves the site."); }
    else { c2.fix = "Serve the site over HTTPS on port 443 with a certificate that is valid for the name and includes the full chain; check expiry and the name list (SAN)."; c2.details.push("From the checker's side an expired, mismatched or incomplete certificate and a closed port look alike, so confirm the cause with a TLS tester."); }
    return c2;
  }
  function chkHttp(s) {
    var p = s.http || {}, links = [L.guide, L.mdn_hsts];
    var t = "Plain http redirects to https";
    if (!p.ok) return mk("httpredirect", "transport", t, "warn", 0.7, "Nothing answered on plain http (port 80). That is safe, but visitors who type the bare name or follow an old http:// link get a connection error unless their browser tries https first.",
      { fix: "Answer on port 80 with a permanent redirect (301 or 308) to the https address of the same host.", links: links });
    var st = p.status, loc = p.location;
    if (st >= 300 && st < 400 && loc) {
      if (loc.scheme === "https" && loc.sameHost) {
        var perm = st === 301 || st === 308;
        return mk("httpredirect", "transport", t, "ok", perm ? 1 : 0.9, "http:// redirects to https (" + st + ", to " + loc.host + ")." + (perm ? "" : " A temporary redirect (" + st + ") works, but a permanent one (301/308) lets browsers and search engines remember it."), { links: links });
      }
      if (loc.scheme === "https") return mk("httpredirect", "transport", t, "warn", 0.5, "http:// redirects to https, but to a different host (" + loc.host + "). That host was not checked.",
        { fix: "Redirect http first to https on the same host, then redirect to the final host. That avoids one unprotected hop to a name that has no HSTS.", links: links });
      return mk("httpredirect", "transport", t, "fail", 0, "http:// redirects, but not to https (target scheme: " + loc.scheme + ").", { fix: "Change the port-80 redirect to point to the https:// address of the site.", links: links });
    }
    if (st >= 300 && st < 400) return mk("httpredirect", "transport", t, "fail", 0, "http:// answers with a redirect that has no usable target.", { fix: "Redirect http:// to the https:// address of the same host.", links: links });
    return mk("httpredirect", "transport", t, "fail", 0, "http:// serves the site (HTTP " + st + ") instead of redirecting to https. Anything sent over that connection can be read or changed on the network.",
      { fix: "Answer on port 80 with a permanent redirect (301 or 308) to the https address and send Strict-Transport-Security on https responses.", links: links });
  }
  function chkHsts(h, host) {
    var v = h["strict-transport-security"], links = [L.guide, L.mdn_hsts, L.rfc6797, L.preload];
    var t = "HSTS (Strict-Transport-Security)";
    if (!v) return mk("hsts", "transport", t, "fail", 0, "No Strict-Transport-Security header on https://" + host + "/. Browsers will keep trying plain http first on a visitor's first request.",
      { fix: "Send Strict-Transport-Security: max-age=31536000; includeSubDomains on https responses. Start with a short max-age such as 300 seconds, check that nothing breaks, then raise it to one year. Do not add includeSubDomains until every subdomain works over https.", links: links });
    var p = parseHsts(v), rec = ["Strict-Transport-Security: " + v];
    if (p.invalid) return mk("hsts", "transport", t, "fail", 0, "The header is present but has no valid max-age, so browsers ignore it.", { records: rec, fix: "Use the form max-age=31536000; includeSubDomains (max-age in whole seconds).", links: links });
    if (p.maxAge === 0) return mk("hsts", "transport", t, "fail", 0, "max-age=0 tells browsers to forget HSTS for this host. That is a deliberate way to switch it off, not protection.", { records: rec, fix: "Set max-age to at least 31536000 (one year) once https works everywhere.", links: links });
    var YEAR = 31536000, details = [], score;
    if (p.maxAge >= YEAR) { score = 0.8; } else if (p.maxAge >= 2592000) { score = 0.6; details.push("max-age is " + p.maxAge + " seconds (" + Math.round(p.maxAge / 86400) + " days). One year (31536000) is the usual target and the minimum for the preload list."); } else { score = 0.3; details.push("max-age is only " + p.maxAge + " seconds (" + Math.round(p.maxAge / 3600) + " hours at most). Fine while testing, too short to protect returning visitors."); }
    if (p.includeSub) score += 0.1; else details.push("No includeSubDomains: subdomains are not covered. Add it after you have confirmed that every subdomain works over https.");
    if (p.preload && p.includeSub && p.maxAge >= YEAR) score += 0.1;
    else if (p.preload) details.push("The preload token is set, but the preload list also requires max-age of at least one year and includeSubDomains.");
    else details.push("preload is optional. Submit to the preload list only after reading its requirements: removal takes a long time.");
    score = Math.min(1, score);
    var status = p.maxAge >= YEAR ? "ok" : "warn";
    var c = mk("hsts", "transport", t, status, score, status === "ok" ? "HSTS is set with max-age of " + p.maxAge + " seconds" + (p.includeSub ? ", includeSubDomains" : "") + (p.preload ? " and preload" : "") + "." : "HSTS is set, but max-age is short.", { details: details, records: rec, links: links });
    if (status === "warn") c.fix = "Raise max-age to 31536000 (one year) when you are sure https works for the whole site.";
    return c;
  }
  function chkCsp(h) {
    var v = h["content-security-policy"], ro = h["content-security-policy-report-only"], links = [L.guide, L.mdn_csp, L.csp3, L.owaspCheat];
    var t = "Content-Security-Policy";
    if (!v) {
      var c0 = mk("csp", "browser", t, ro ? "warn" : "fail", ro ? 0.15 : 0, ro ? "Only a Content-Security-Policy-Report-Only header is sent. It reports violations but blocks nothing." : "No Content-Security-Policy header. Browsers apply no restriction on where scripts, frames and other content may load from, so one injected script runs with full page rights.",
        { details: ["A policy set with a <meta> tag is not visible to this check (the page body is not read), and frame-ancestors does not work in a <meta> tag."], records: ro ? ["Content-Security-Policy-Report-Only: " + ro.slice(0, 300)] : [],
          fix: "Start with a report-only policy that matches your real content, fix what it reports, then enforce it. A good first target: default-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'self'. Avoid 'unsafe-inline' in script-src; use nonces or hashes instead.", links: links });
      return c0;
    }
    var pols = parseCsp(v), a = analyseCsp(pols), details = [], score = 0.4;
    if (a.scriptControl) { score += 0.2; if (a.strict) score += 0.2; }
    if (a.frameAncestors) score += 0.1;
    if (a.objectNone) score += 0.05;
    if (a.baseUri) score += 0.05;
    if (!a.scriptControl) details.push("No script-src or default-src: scripts can load from anywhere.");
    if (a.scriptControl && !a.strict) { if (a.inline) details.push("script-src allows 'unsafe-inline' without a nonce or hash, which lets injected inline scripts run."); if (a.wildcard) details.push("script-src allows a wildcard or a whole scheme (*, https:, data:), which lets scripts load from any host."); }
    if (a.evalOk) details.push("'unsafe-eval' is allowed, which permits string-to-code functions such as eval().");
    if (!a.frameAncestors) details.push("No frame-ancestors directive: any site may embed your pages in a frame (clickjacking). X-Frame-Options can cover this.");
    if (!a.objectNone) details.push("object-src is not 'none' (directly or through default-src 'none'), so plugin content is not blocked.");
    if (!a.baseUri) details.push("No base-uri: an injected <base> tag can redirect relative URLs.");
    if (pols.length > 1) details.push(pols.length + " policies are sent. Browsers enforce all of them, so the result is the strictest combination.");
    var good = a.scriptControl && a.strict;
    var status = good && score >= 0.8 ? "ok" : "warn";
    var c = mk("csp", "browser", t, status, Math.min(1, score), status === "ok" ? "An enforced Content-Security-Policy restricts script sources." : "A Content-Security-Policy is sent, but it leaves gaps.", { details: details, records: ["Content-Security-Policy: " + (v.length > 400 ? v.slice(0, 400) + " …" : v)], links: links });
    if (status === "warn") c.fix = "Tighten the policy: remove 'unsafe-inline' and broad sources from script-src (use nonces or hashes), add frame-ancestors, object-src 'none' and base-uri 'self'. Test in report-only mode first.";
    c._csp = a;
    return c;
  }
  function chkXfo(h, cspCheck) {
    var v = h["x-frame-options"], links = [L.guide, L.mdn_xfo, L.mdn_csp], t = "Clickjacking protection (X-Frame-Options / frame-ancestors)";
    var fa = cspCheck && cspCheck._csp && cspCheck._csp.frameAncestors;
    var val = v ? v.trim().toUpperCase() : "";
    if (fa) return mk("xfo", "browser", t, "ok", 1, "Framing is controlled by the CSP frame-ancestors directive" + (v ? " (X-Frame-Options: " + v + " is also sent)." : ". X-Frame-Options is not needed alongside it, although some older browsers only understand that header."), { links: links });
    if (val === "DENY" || val === "SAMEORIGIN") return mk("xfo", "browser", t, "ok", 1, "X-Frame-Options: " + v + " stops other sites from framing the pages.", { details: ["frame-ancestors in the CSP is the modern replacement and also allows named partner sites."], links: links });
    if (/^ALLOW-FROM/.test(val)) return mk("xfo", "browser", t, "warn", 0.3, "X-Frame-Options: ALLOW-FROM is obsolete and ignored by current browsers, so the page may be frameable.", { fix: "Use Content-Security-Policy: frame-ancestors with the allowed origins (or 'self' / 'none').", links: links });
    if (v) return mk("xfo", "browser", t, "warn", 0.3, "X-Frame-Options has an unrecognised value (" + v.slice(0, 40) + "), so browsers ignore it.", { fix: "Use DENY or SAMEORIGIN, or better, Content-Security-Policy: frame-ancestors 'self'.", links: links });
    return mk("xfo", "browser", t, "warn", 0, "Neither X-Frame-Options nor a CSP frame-ancestors directive is sent, so other sites can embed these pages in a frame.", { fix: "Send Content-Security-Policy: frame-ancestors 'self' (or 'none'). Add X-Frame-Options: SAMEORIGIN for older browsers if you need to.", links: links });
  }
  function chkXcto(h) {
    var v = h["x-content-type-options"], t = "X-Content-Type-Options", links = [L.guide, L.mdn_xcto, L.owasp];
    if (v && v.split(",")[0].trim().toLowerCase() === "nosniff") return mk("xcto", "browser", t, "ok", 1, "X-Content-Type-Options: nosniff stops browsers from guessing a different content type than the server declared.", { links: links });
    if (v) return mk("xcto", "browser", t, "warn", 0, "X-Content-Type-Options has the value " + v.slice(0, 30) + ". The only valid value is nosniff.", { fix: "Send X-Content-Type-Options: nosniff.", links: links });
    return mk("xcto", "browser", t, "warn", 0, "X-Content-Type-Options is missing, so browsers may treat a response as another content type than the server declared.", { fix: "Send X-Content-Type-Options: nosniff on all responses.", links: links });
  }
  var REF_OK = ["no-referrer", "same-origin", "strict-origin", "strict-origin-when-cross-origin"], REF_MID = ["origin", "origin-when-cross-origin", "no-referrer-when-downgrade"], REF_ALL = REF_OK.concat(REF_MID, ["unsafe-url"]);
  function chkReferrer(h) {
    var v = h["referrer-policy"], t = "Referrer-Policy", links = [L.guide, L.mdn_ref, L.owasp];
    if (!v) return mk("referrer", "browser", t, "warn", 0.5, "No Referrer-Policy header. Current browsers default to strict-origin-when-cross-origin, so the practical risk is low, but declaring a policy makes the behaviour explicit and consistent.",
      { fix: "Send Referrer-Policy: strict-origin-when-cross-origin (or no-referrer if you never need referrers).", links: links });
    var toks = v.split(",").map(function (x) { return x.trim().toLowerCase(); }).filter(function (x) { return REF_ALL.indexOf(x) >= 0; });
    var eff = toks.length ? toks[toks.length - 1] : null;
    if (!eff) return mk("referrer", "browser", t, "warn", 0.2, "Referrer-Policy has no recognised value (" + v.slice(0, 40) + "), so browsers ignore it.", { fix: "Send Referrer-Policy: strict-origin-when-cross-origin.", links: links });
    if (REF_OK.indexOf(eff) >= 0) return mk("referrer", "browser", t, "ok", 1, "Referrer-Policy: " + eff + " limits what other sites learn about the pages visitors came from.", { links: links });
    if (eff === "unsafe-url") return mk("referrer", "browser", t, "warn", 0.1, "Referrer-Policy: unsafe-url sends the full address, including path and query, to every site that is linked or loaded, even over http.", { fix: "Use strict-origin-when-cross-origin or no-referrer.", links: links });
    return mk("referrer", "browser", t, "warn", 0.6, "Referrer-Policy: " + eff + " is weaker than the usual recommendation.", { details: ["origin and origin-when-cross-origin also send the origin over a downgrade to http; no-referrer-when-downgrade sends full addresses to other https sites."], fix: "Use strict-origin-when-cross-origin or no-referrer.", links: links });
  }
  function chkPermissions(h) {
    var v = h["permissions-policy"], t = "Permissions-Policy", links = [L.guide, L.mdn_perm, L.owasp];
    if (v) return mk("permissions", "browser", t, "ok", 1, "A Permissions-Policy limits which browser features (camera, microphone, geolocation and similar) the page and its frames may use.", { records: ["Permissions-Policy: " + (v.length > 200 ? v.slice(0, 200) + " …" : v)], links: links });
    return mk("permissions", "browser", t, "warn", 0.4, "No Permissions-Policy header. This is optional hardening with a low weight in this check: it restricts powerful browser features that your site does not use, including in embedded third-party frames.",
      { fix: "Send a policy that switches off unused features, for example Permissions-Policy: camera=(), microphone=(), geolocation=().", links: links });
  }
  var SESSIONISH = /(sess|sid|auth|token|jwt|login|csrf|xsrf)/i;
  function chkCookies(s) {
    var cs = (s.https && s.https.cookies) || [], t = "Cookies (Secure, HttpOnly, SameSite)", links = [L.guide, L.mdn_cookies, L.owasp];
    if (!cs.length) return mk("cookies", "cookies", t, "ok", 1, "The start page response sets no cookies. Cookies set later by scripts or other pages are not visible to this check.", { links: links });
    var sev = 0, bad = [], hard = false;
    cs.forEach(function (c) {
      var is = [];
      if (!c.secure) { is.push("no Secure flag (the cookie can also be sent over plain http)"); sev += 2; if (SESSIONISH.test(c.name)) hard = true; }
      if (!c.httpOnly) { is.push("no HttpOnly flag (page scripts can read it; that is fine only if scripts need it)"); sev += 1; if (SESSIONISH.test(c.name)) hard = true; }
      if (!c.sameSite) { is.push("no SameSite attribute"); sev += 1; }
      else if (c.sameSite === "invalid") { is.push("invalid SameSite value"); sev += 1; }
      else if (c.sameSite === "none" && !c.secure) { is.push("SameSite=None without Secure (browsers reject it)"); sev += 2; }
      if (/^__host-/i.test(c.name) && (!c.secure || c.path !== "/" || c.domain)) { is.push("the __Host- prefix requires Secure, Path=/ and no Domain attribute"); sev += 2; }
      if (/^__secure-/i.test(c.name) && !c.secure) { is.push("the __Secure- prefix requires the Secure flag"); sev += 2; }
      if (is.length) bad.push(c.name + ": " + is.join("; "));
    });
    var score = Math.max(0, 1 - sev / (4 * cs.length));
    if (!bad.length) return mk("cookies", "cookies", t, "ok", 1, cs.length + " cookie(s) set on the start page, all with Secure, HttpOnly and SameSite.", { links: links });
    var c2 = mk("cookies", "cookies", t, hard ? "fail" : "warn", score, bad.length + " of " + cs.length + " cookie(s) set on the start page lack protective attributes.", { details: bad.slice(0, 8),
      fix: "Set Secure and HttpOnly on session and authentication cookies and give every cookie an explicit SameSite value (Lax is a sensible default). Cookies that scripts must read, such as some consent cookies, can stay without HttpOnly.", links: links });
    c2.details.push("Only cookies set by the start page response are visible here. Cookie values are never read or returned.");
    return c2;
  }
  function chkLeak(h) {
    var t = "Server and technology disclosure", links = [L.guide, L.owasp, L.owaspCheat], found = [];
    var sv = h["server"]; if (sv && /\d+\.\d+|\/\d/.test(sv)) found.push("Server: " + sv);
    if (h["x-powered-by"]) found.push("X-Powered-By: " + h["x-powered-by"]);
    if (h["x-aspnet-version"]) found.push("X-AspNet-Version: " + h["x-aspnet-version"]);
    if (h["x-aspnetmvc-version"]) found.push("X-AspNetMvc-Version: " + h["x-aspnetmvc-version"]);
    if (!found.length) return mk("leak", "cookies", t, "ok", 1, "No version numbers or framework names in the Server, X-Powered-By or X-AspNet-Version headers" + (sv ? " (Server: " + sv.slice(0, 40) + ")." : "."), { links: links });
    return mk("leak", "cookies", t, "warn", 0.4, "Response headers reveal software or version details. This is hygiene rather than a vulnerability: it saves a scanner the work of guessing, and it shows how current your software looks.", { records: found,
      fix: "Remove or genericise these headers in the web server, framework or reverse proxy (for example, turn off X-Powered-By and set the Server token to the product name only). Keep patching either way: hiding a version does not fix it.", links: links });
  }
  function chkTlsInfo(s) {
    if (!(s.https && s.https.ok)) return null;
    return mk("tlsinfo", "transport", "Certificate details and TLS versions (not assessed)", "info", null,
      "This check cannot read the certificate's expiry date, its issuer, the TLS protocol versions or the cipher suites. Cloudflare's network accepted the connection, which only shows that the chain was valid when the check ran.",
      { details: ["Use a dedicated TLS tester for protocol versions and cipher suites, and monitor certificate expiry in your own tooling."], links: [L.testssl, L.guide] });
  }

  /* s = Worker response; returns a report */
  function judge(s, now) {
    var d = s.domain, https = s.https || {}, h = https.headers || {}, host = https.finalHost || d;
    var checks = [chkHttps(s)];
    if (https.ok) {
      var csp = chkCsp(h);
      checks = checks.concat([chkHttp(s), chkHsts(h, host), chkTlsInfo(s), csp, chkXfo(h, csp), chkXcto(h), chkReferrer(h), chkPermissions(h), chkCookies(s), chkLeak(h)]);
      checks.forEach(function (c) { delete c._csp; });
    }
    var wsum = 0, ssum = 0, counts = { ok: 0, warn: 0, fail: 0, info: 0 };
    checks.forEach(function (c) { counts[c.status]++; if (c.weight && c.score !== null) { wsum += c.weight; ssum += c.weight * c.score; } });
    var assessed = !!https.ok;
    var score = assessed && wsum ? Math.round(100 * ssum / wsum) : null;
    return { tool: "website", domain: d, heading: "Report for " + d, assessed: assessed, score: score === null ? 0 : score, grade: score === null ? "–" : R.grade(score), counts: counts, checks: checks, finalHost: host, generated: (now || new Date()).toISOString() };
  }
  function payload(rep) {
    return { tool: "website", domain: rep.domain, score: rep.score, grade: /^[ABCDF]$/.test(rep.grade) ? rep.grade : "F", generated: rep.generated,
      checks: rep.checks.map(function (c) { return { id: c.id, title: c.title, status: c.status, summary: String(c.summary).slice(0, 300), fix: String(c.fix || "").slice(0, 300) }; }) };
  }
  var NEXT = [L.guide, L.headersTool, L.testssl, L.domainCheck, { t: "Check: Microsoft 365 security self-assessment", u: "tools/m365-self-assessment/" }];
  var OPTS = { groups: GROUPS, next: NEXT, kicker: "Website security headers & TLS check (prototype)", disclaimer: "Only the public start page response headers of the domain were requested; the page content was not read. A grade here is Tenant Recipes' own weighting, not a certification.",
    scoreNote: "The grade uses Tenant Recipes' own weights (see How the grade works) and covers only what a single request to the start page can show." };
  var API = { normDomain: normDomain, parseHsts: parseHsts, parseCsp: parseCsp, analyseCsp: analyseCsp, judge: judge, payload: payload, reportHtml: function (rep) { return R.reportHtml(rep, OPTS); }, LINKS: L, WEIGHTS: WEIGHTS, GROUPS: GROUPS, NEXT: NEXT };
  if (typeof module !== "undefined" && module.exports) { module.exports = API; return; }
  root.TRWebsiteCheck = API;

  /* ================= UI ================= */
  var el = R.el;
  var cs = document.currentScript;
  var REL = (cs && cs.getAttribute("data-rel")) || "../../", ENDPOINT = ((cs && cs.getAttribute("data-endpoint")) || "").replace(/\/$/, ""), SITEKEY = (cs && cs.getAttribute("data-sitekey")) || "";
  var EMAIL_ON = (cs && cs.getAttribute("data-email")) === "1";
  var last = null, runs = [];
  function render(rep) {
    var out = document.getElementById("sc-out"); out.textContent = "";
    if (!rep.assessed) {
      out.appendChild(el("h2", "", rep.heading));
      out.appendChild(el("p", "fine", "No grade: the start page could not be assessed."));
      R.renderChecks(out, { heading: rep.heading, grade: "F", score: 0, counts: rep.counts, generated: rep.generated, checks: rep.checks }, OPTS, REL);
      var sm = out.querySelector(".mdc-sum"); if (sm) sm.hidden = true;
      return;
    }
    var bar = el("div", "mdc-bar sc-actions");
    var dl = el("button", "btn", "Download report (HTML)"); dl.type = "button";
    var pr = el("button", "btn", "Save as PDF / print"); pr.type = "button";
    var em = el("button", "btn p", "Email me this report"); em.type = "button";
    dl.addEventListener("click", function () { R.downloadHtml("website-security-check-" + rep.domain + ".html", API.reportHtml(rep)); });
    pr.addEventListener("click", function () { window.print(); });
    em.addEventListener("click", function () { var f = document.getElementById("sc-mail"); f.hidden = false; f.scrollIntoView({ behavior: "smooth", block: "start" }); document.getElementById("sc-email").focus(); });
    R.renderChecks(out, rep, OPTS, REL);
    bar.appendChild(dl); bar.appendChild(pr); if (EMAIL_ON) bar.appendChild(em);
    out.insertBefore(bar, out.querySelector(".sc-group"));
    out.appendChild(el("p", "fine", OPTS.disclaimer + " Headers can differ per page and per visitor (for example behind a CDN or a bot filter). Verify findings in your own environment before changing production. Provided as is, without warranty."));
    var nx = el("section", "sc-next"); nx.appendChild(el("h3", "", "Where to go next"));
    var ul = el("ul"); NEXT.forEach(function (l) { var li = el("li"); li.appendChild(R.linkEl(l, REL)); ul.appendChild(li); }); nx.appendChild(ul); out.appendChild(nx);
    var mb = document.getElementById("sc-mail"); if (mb) mb.hidden = true;
    out.focus();
  }
  function init() {
    var form = document.getElementById("sc-form"); if (!form) return;
    var input = document.getElementById("sc-domain"), err = document.getElementById("sc-error"), btn = form.querySelector("button[type=submit]");
    form.addEventListener("submit", function (ev) {
      ev.preventDefault(); err.hidden = true;
      if (!ENDPOINT) { err.textContent = "The check needs the Tenant Recipes Worker, which is not connected on this page."; err.hidden = false; return; }
      var d = normDomain(input.value);
      if (!d) { err.textContent = "That doesn't look like a public domain name. Type something like contoso.com."; err.hidden = false; return; }
      var now = Date.now(); runs = runs.filter(function (t) { return now - t < 60000; });
      if (runs.length >= 4) { err.textContent = "Too many checks in a short time. Please wait a minute."; err.hidden = false; return; }
      runs.push(now); btn.disabled = true; btn.textContent = "Checking…";
      window.fetch(ENDPOINT + "/api/web-check?domain=" + encodeURIComponent(d), { credentials: "omit", referrerPolicy: "no-referrer", cache: "no-store" })
        .then(function (r) { return r.json().then(function (j) { if (!r.ok) { var e = new Error(r.status === 429 ? "The check is rate limited right now. Please try again later." : "The check service answered with an error (" + r.status + ")."); throw e; } return j; }); })
        .then(function (j) { var rep = judge(j); last = rep; render(rep); })
        .catch(function (e) { err.textContent = e.message && /rate limited|answered with/.test(e.message) ? e.message : "The check service could not be reached."; err.hidden = false; })
        .then(function () { btn.disabled = false; btn.textContent = "Run check"; });
    });
    R.initMail({ endpoint: ENDPOINT, sitekey: SITEKEY, getReport: function () { return last && last.assessed ? last : null; }, payload: payload });
    var q = /[?&]domain=([^&]+)/.exec(location.search);
    if (q && ENDPOINT) { var dd = normDomain(decodeURIComponent(q[1])); if (dd) input.value = dd;   /* prefill only: a link must never start a check by itself */ }
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})(typeof window !== "undefined" ? window : globalThis);
