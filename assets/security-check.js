/* Tenant Recipes: automated domain & Microsoft 365 security check (prototype, draft/automated-checks).
   Runs in the visitor's browser. Public DNS is read over DNS-over-HTTPS straight from Cloudflare (fallback Google).
   Public Entra discovery uses login.microsoftonline.com/<domain>/.well-known/openid-configuration (CORS: *).
   Nothing is sent to Tenant Recipes unless the visitor explicitly asks to have the report e-mailed. */
(function (root) {
  "use strict";
  var TYPES = { A: 1, CNAME: 5, MX: 15, TXT: 16, SRV: 33, CAA: 257 };
  var DOH = [
    function (n, t) { return "https://cloudflare-dns.com/dns-query?name=" + encodeURIComponent(n) + "&type=" + t; },
    function (n, t) { return "https://dns.google/resolve?name=" + encodeURIComponent(n) + "&type=" + t; }
  ];
  var L = {
    mail: { t: "Mail DNS checker (SPF, DKIM, DMARC, MTA-STS, CAA)", u: "tools/mail-dns-checker.html" },
    autodiscover: { t: "Recipe: Exchange EWS cross-tenant sharing inventory", u: "recipes/exchange-ews-cross-tenant-sharing-inventory.html" },
    autopilot: { t: "Recipe: Troubleshoot Autopilot enrollment", u: "recipes/autopilot-troubleshoot-enrollment.html" },
    website: { t: "Guide: Secure your website", u: "guides/secure-your-website.html" },
    consent: { t: "Recipe: Restrict user consent in Entra ID", u: "recipes/entra-user-consent-restrict.html" },
    g_email: { t: "Guide: SPF, DKIM and DMARC for Microsoft 365", u: "guides/m365-email-authentication-spf-dkim-dmarc.html" },
    g_mtasts: { t: "Guide: MTA-STS, TLS-RPT and BIMI for Exchange Online", u: "guides/exchange-online-mta-sts-tls-rpt-bimi.html" },
    g_dns: { t: "Guide: DNS for Microsoft 365 (Autodiscover, Intune, Teams)", u: "guides/microsoft-365-dns-records-autodiscover-intune-teams.html" },
    g_dnssec: { t: "Guide: DNSSEC, CAA and SMTP DANE", u: "guides/dnssec-caa-microsoft-365-domains.html" },
    g_ca: { t: "Guide: Conditional Access baseline, report-only to enforced", u: "guides/conditional-access-baseline-report-only-to-enforced.html" },
    g_mfa: { t: "Guide: Phishing-resistant MFA and passkeys in Entra ID", u: "guides/entra-phishing-resistant-mfa-passkeys.html" },
    g_laps: { t: "Guide: Windows LAPS with Intune", u: "guides/windows-laps-intune.html" },
    g_sync: { t: "Guide: Entra Connect and Cloud Sync hardening", u: "guides/entra-connect-sync-hardening.html" },
    t_web: { t: "Check: website security headers and TLS", u: "tools/website-security-check/" },
    t_sa: { t: "Check: Microsoft 365 security self-assessment", u: "tools/m365-self-assessment/" },
    g_pim: { t: "Guide: Entra PIM for admin roles (just-in-time access)", u: "guides/entra-pim-admin-roles-just-in-time.html" },
    g_defender: { t: "Guide: Defender for Office 365 preset policies, Safe Links and Safe Attachments", u: "guides/defender-office-365-preset-policies-safe-links-attachments.html" },
    g_consent: { t: "Guide: App consent governance in Entra ID", u: "guides/entra-app-consent-governance.html" },
    g_audit: { t: "Guide: Incident-ready audit logging in Microsoft 365", u: "guides/microsoft-365-audit-log-incident-ready.html" },
    g_compliance: { t: "Guide: Intune compliance for Windows and compliant-device access", u: "guides/intune-windows-compliance-require-compliant-device.html" },
    rfc8301: { t: "RFC 8301: cryptographic algorithm and key usage update for DKIM", u: "https://www.rfc-editor.org/rfc/rfc8301.html" },
    learn_auth: { t: "Microsoft Learn: Email authentication in Microsoft 365", u: "https://learn.microsoft.com/en-us/defender-office-365/email-authentication-about" },
    learn_dkim: { t: "Microsoft Learn: DKIM in Microsoft 365", u: "https://learn.microsoft.com/en-us/defender-office-365/email-authentication-dkim-configure" },
    learn_dmarc: { t: "Microsoft Learn: DMARC in Microsoft 365", u: "https://learn.microsoft.com/en-us/defender-office-365/email-authentication-dmarc-configure" },
    learn_spf: { t: "Microsoft Learn: SPF in Microsoft 365", u: "https://learn.microsoft.com/en-us/defender-office-365/email-authentication-spf-configure" },
    learn_mtasts: { t: "Microsoft Learn: MTA-STS for Exchange Online", u: "https://learn.microsoft.com/en-us/exchange/security-and-compliance/enhance-mail-flow-using-strict-transport-security" },
    learn_dns: { t: "Microsoft Learn: DNS records for Microsoft 365", u: "https://learn.microsoft.com/en-us/microsoft-365/admin/get-help-with-domains/create-dns-records-at-any-dns-hosting-provider" },
    learn_domains: { t: "Microsoft Learn: Add a custom domain to Microsoft Entra ID", u: "https://learn.microsoft.com/en-us/entra/fundamentals/add-custom-domain" },
    rfc8461: { t: "RFC 8461: MTA-STS", u: "https://www.rfc-editor.org/rfc/rfc8461.html" },
    rfc8460: { t: "RFC 8460: TLS-RPT", u: "https://www.rfc-editor.org/rfc/rfc8460.html" },
    rfc8659: { t: "RFC 8659: CAA", u: "https://www.rfc-editor.org/rfc/rfc8659.html" },
    rfc7505: { t: "RFC 7505: Null MX", u: "https://www.rfc-editor.org/rfc/rfc7505.html" },
    rfc4033: { t: "RFC 4033: DNSSEC introduction", u: "https://www.rfc-editor.org/rfc/rfc4033.html" },
    bimi: { t: "BIMI Group", u: "https://bimigroup.org/" }
  };

  function normDomain(input) {
    var d = String(input || "").trim().toLowerCase();
    d = d.replace(/^[a-z]+:\/\//, "").replace(/^[^@\s]*@/, "").split(/[\/?#:\s]/)[0].replace(/\.$/, "");
    if (typeof URL !== "undefined" && /[^\x00-\x7f]/.test(d)) { try { d = new URL("http://" + d).hostname; } catch (e) { return null; } }
    if (d.length > 253 || !/^(?=.{1,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/.test(d)) return null;
    if (/\.(local|localhost|internal|lan|home|arpa|test|invalid|example)$/.test(d)) return null;
    if (/^\d+\.\d+\.\d+\.\d+$/.test(d)) return null;
    return d;
  }
  function txtJoin(data) {
    var s = String(data), out = "", m, re = /"((?:[^"\\]|\\.)*)"/g, any = false;
    while ((m = re.exec(s))) { any = true; out += m[1]; }
    if (!any) out = s;
    return out.replace(/\\(\d{3})/g, function (_, n) { return String.fromCharCode(parseInt(n, 10)); }).replace(/\\(.)/g, "$1");
  }
  function makeResolver(fetchFn) {
    var cache = {};
    function one(i, name, type) {
      return fetchFn(DOH[i](name, type), { headers: { accept: "application/dns-json" }, credentials: "omit", referrerPolicy: "no-referrer", cache: "no-store" })
        .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); });
    }
    return function resolve(name, type) {
      var key = name + "|" + type;
      if (!cache[key]) {
        cache[key] = one(0, name, type).catch(function () { return one(1, name, type); }).then(function (j) {
          if (j.Status !== 0 && j.Status !== 3) throw new Error("DNS error (RCODE " + j.Status + ") for " + name + " " + type);
          return { status: j.Status, ad: !!j.AD, answers: (j.Answer || []).filter(function (a) { return a.type === TYPES[type]; }).map(function (a) { return a.data; }) };
        });
      }
      return cache[key];
    };
  }
  function txt(resolve, name) { return resolve(name, "TXT").then(function (r) { return r.answers.map(txtJoin); }); }
  function cname(resolve, name) { return resolve(name, "CNAME").then(function (r) { return r.answers.map(function (a) { return String(a).replace(/\.$/, "").toLowerCase(); }); }); }
  function tags(rec) { var o = {}; String(rec).split(";").forEach(function (p) { var i = p.indexOf("="); if (i > 0) o[p.slice(0, i).trim().toLowerCase()] = p.slice(i + 1).trim(); }); return o; }
  function parseMx(data) { var m = String(data).trim().split(/\s+/); return { pref: parseInt(m[0], 10), host: (m[1] || "").replace(/\.$/, "").toLowerCase() }; }
  function isM365Mx(h) { return /\.mail\.protection\.outlook\.com$/.test(h) || /\.mx\.microsoft$/.test(h); }
  function C(id, title, group, weight) { return { id: id, title: title, group: group, weight: weight, status: "info", score: null, summary: "", details: [], records: [], fix: "", links: [] }; }
  function set(c, status, score, summary) { c.status = status; c.score = score; c.summary = summary; return c; }

  function spfLookups(resolve, domain, seen, depth) {
    seen = seen || {}; depth = depth || 0;
    var res = { lookups: 0, errors: [], includes: [] };
    if (seen[domain]) { res.errors.push("SPF loop via " + domain); return Promise.resolve(res); }
    seen[domain] = true;
    if (depth > 10) { res.errors.push("SPF nesting too deep at " + domain); return Promise.resolve(res); }
    return txt(resolve, domain).then(function (recs) {
      var spf = recs.filter(function (r) { return /^v=spf1(\s|$)/i.test(r); });
      if (!spf.length) { res.errors.push(domain + " has no SPF record (permerror)"); return res; }
      if (spf.length > 1) res.errors.push(domain + " has " + spf.length + " SPF records (permerror)");
      var terms = spf[0].split(/\s+/).slice(1).filter(Boolean), chain = Promise.resolve(), hasAll = terms.some(function (t) { return /^[+\-~?]?all$/i.test(t); });
      terms.forEach(function (t) {
        var m = t.replace(/^[+\-~?]/, ""), low = m.toLowerCase(), target = null;
        if (/^include:/.test(low)) { res.lookups++; target = m.slice(8); res.includes.push(target.toLowerCase()); }
        else if (/^redirect=/.test(low)) { res.lookups++; if (!hasAll) target = m.slice(9); }
        else if (/^(a|mx|ptr)(:|\/|$)/.test(low) || /^exists:/.test(low)) res.lookups++;
        if (target && target.indexOf("%") < 0) {
          chain = chain.then(function () {
            return spfLookups(resolve, target.toLowerCase().replace(/\.$/, ""), seen, depth + 1).then(function (sub) {
              res.lookups += sub.lookups; res.errors = res.errors.concat(sub.errors); res.includes = res.includes.concat(sub.includes);
            });
          });
        }
      });
      return chain.then(function () { return res; });
    });
  }

  /* ---------- mail ---------- */
  function checkMx(resolve, d) {
    var c = C("mx", "MX (where mail is received)", "mail", 6);
    c.links = [L.g_dns, L.learn_dns, L.rfc7505];
    return resolve(d, "MX").then(function (r) {
      var mx = r.answers.map(parseMx).sort(function (a, b) { return a.pref - b.pref; });
      c.records = mx.map(function (m) { return m.pref + " " + m.host; });
      c.nx = r.status === 3;
      c.ad = r.ad;
      c.parked = mx.length === 1 && (mx[0].host === "" || mx[0].host === ".");
      c.m365 = mx.some(function (m) { return isM365Mx(m.host); });
      c.hosts = mx;
      if (c.nx) return set(c, "fail", 0, "The domain does not exist (NXDOMAIN).");
      if (!mx.length) return set(c, "warn", 0.3, "No MX record. If the domain should receive mail, publish MX records. If it never receives mail, publish a null MX (0 .) together with SPF -all and DMARC p=reject.");
      if (c.parked) { c.records = ["0 ."]; return set(c, "ok", 1, "Null MX: the domain declares that it accepts no mail (RFC 7505)."); }
      if (c.m365) return set(c, "ok", 1, "Mail is received by Exchange Online.");
      return set(c, "info", 0.8, "Mail is received by another provider (" + mx.map(function (m) { return m.host; }).join(", ") + ").");
    });
  }
  function checkSpf(resolve, d, mx) {
    var c = C("spf", "SPF", "mail", 25);
    c.links = [L.g_email, L.learn_spf, L.mail];
    return txt(resolve, d).then(function (recs) {
      var spf = recs.filter(function (r) { return /^v=spf1(\s|$)/i.test(r); });
      c.records = spf;
      if (!spf.length) { c.fix = "Publish one TXT record starting with v=spf1 that lists every service allowed to send as this domain, ending in -all (or ~all while you test). A domain that sends no mail uses \"v=spf1 -all\"."; return set(c, "fail", 0, "No SPF record. Receivers cannot tell which servers may send mail as this domain."); }
      if (spf.length > 1) { c.fix = "Merge the records into a single v=spf1 record. More than one SPF record is a permanent error."; return set(c, "fail", 0, spf.length + " SPF records found. SPF allows only one, so receivers treat this as permerror."); }
      return spfLookups(resolve, d, {}, 0).then(function (lk) {
        var terms = spf[0].trim().split(/\s+/), last = terms[terms.length - 1].toLowerCase();
        var m = last.match(/^([+\-~?]?)all$/), all = m ? (m[1] || "+") : null;
        var redirect = terms.some(function (t) { return /^redirect=/i.test(t); });
        c.includesM365 = lk.includes.some(function (i) { return /(^|\.)spf\.protection\.outlook\.com$/.test(i); });
        c.details.push("DNS-querying terms (include, a, mx, ptr, exists, redirect), counted recursively: " + lk.lookups + " of the allowed 10.");
        if (lk.errors.length) { c.details = c.details.concat(lk.errors); c.fix = "Fix the referenced SPF records (missing include targets or loops cause permerror)."; return set(c, "fail", 0.1, "The SPF record has errors that make evaluation fail."); }
        if (lk.lookups > 10) { c.fix = "Flatten or remove unneeded include: entries so the record needs at most 10 DNS lookups."; return set(c, "fail", 0.2, "SPF needs " + lk.lookups + " DNS lookups. More than 10 is a permerror, so SPF fails for legitimate mail."); }
        if (/\bptr\b| ptr:/i.test(spf[0])) c.details.push("The record uses the ptr mechanism, which RFC 7208 discourages.");
        if (!all && !redirect) { c.fix = "End the record with -all (recommended) or ~all."; return set(c, "warn", 0.5, "The SPF record has no all mechanism, so unlisted servers are treated as neutral."); }
        if (all === "+" || all === "?") { c.fix = "Replace " + last + " with -all once every legitimate sender is listed."; return set(c, "fail", 0.2, "The record ends in " + last + ", which allows any server to send as this domain."); }
        if (all === "~") { c.fix = "When DKIM and DMARC are in place, move from ~all to -all (Microsoft recommends -all for Microsoft 365 domains)."; return set(c, "warn", 0.75, "Ends in ~all (soft fail). Acceptable during rollout; -all is the stronger end state."); }
        if (mx.parked) return set(c, "ok", 1, "Ends in -all (hard fail): no server may send as this domain.");
        return set(c, "ok", 1, "One SPF record, " + lk.lookups + " DNS lookups, ends in -all." + (c.includesM365 ? " Includes Exchange Online Protection." : ""));
      });
    });
  }
  function checkDmarc(resolve, d) {
    var c = C("dmarc", "DMARC", "mail", 30);
    c.links = [L.g_email, L.g_defender, L.learn_dmarc, L.mail];
    return txt(resolve, "_dmarc." + d).then(function (recs) {
      var dm = recs.filter(function (r) { return /^v=DMARC1(\s*;|\s*$)/i.test(r.trim()); });
      c.records = dm;
      if (!dm.length) { c.fix = "Publish _dmarc." + d + " as TXT, starting with \"v=DMARC1; p=none; rua=mailto:<report address>\" to collect reports, then move to quarantine and reject."; return set(c, "fail", 0, "No DMARC record. Receivers get no policy for mail that fails SPF and DKIM alignment, and you get no DMARC reports."); }
      if (dm.length > 1) { c.fix = "Keep exactly one DMARC record."; return set(c, "fail", 0, "More than one DMARC record: receivers ignore DMARC."); }
      var t = tags(dm[0]), p = (t.p || "").toLowerCase(), sp = (t.sp || p).toLowerCase();
      c.details.push("Alignment: DKIM " + ((t.adkim || "r").toLowerCase() === "s" ? "strict" : "relaxed") + ", SPF " + ((t.aspf || "r").toLowerCase() === "s" ? "strict" : "relaxed") + (t.adkim || t.aspf ? "." : " (defaults)."));
      if (t.rua) c.details.push("Aggregate reports (rua) go to " + t.rua + "."); else c.details.push("No rua address: you will not receive aggregate reports.");
      if (t.pct && t.pct !== "100") c.details.push("pct=" + t.pct + ": the policy applies to only part of the mail.");
      if (!p) { c.fix = "Add p=none, p=quarantine or p=reject."; return set(c, "fail", 0.1, "The DMARC record has no p= policy."); }
      if (p === "none") { c.fix = "Review the aggregate reports, make sure legitimate senders pass SPF or DKIM aligned, then move to p=quarantine and finally p=reject."; return set(c, "warn", 0.4, "p=none only monitors. Spoofed mail is not quarantined or rejected."); }
      if (p === "quarantine") { c.fix = "After reviewing reports, move to p=reject."; if (sp === "none") c.details.push("Subdomain policy sp=none weakens protection for subdomains."); return set(c, "warn", 0.8, "p=quarantine: failing mail goes to junk. p=reject is the end goal Microsoft describes."); }
      if (p === "reject") {
        if (sp === "none") { c.fix = "Set sp=quarantine or sp=reject (or remove sp so subdomains inherit p)."; return set(c, "warn", 0.8, "p=reject, but subdomains use sp=none."); }
        return set(c, "ok", 1, "p=reject: mail that fails DMARC is rejected." + (t.rua ? "" : " Consider adding rua to keep visibility."));
      }
      c.fix = "Use p=none, p=quarantine or p=reject.";
      return set(c, "fail", 0.1, "Unknown DMARC policy p=" + p + ".");
    });
  }
  function checkDkim(resolve, d, mx, spf) {
    var c = C("dkim", "DKIM (Microsoft 365 selectors)", "mail", 20);
    c.links = [L.g_email, L.learn_dkim, L.mail];
    var expect = mx.m365 || spf.includesM365;
    return Promise.all(["selector1", "selector2"].map(function (sel) {
      return resolve(sel + "._domainkey." + d, "CNAME").then(function (r) {
        if (r.answers.length) return { sel: sel, ok: true, rec: r.answers[0] };
        return txt(resolve, sel + "._domainkey." + d).then(function (t) { return { sel: sel, ok: t.some(function (x) { return /(^|;)\s*p\s*=\s*[A-Za-z0-9+\/=]/i.test(x); }), rec: t[0] }; });
      });
    })).then(function (res) {
      var ok = res.filter(function (x) { return x.ok; });
      c.records = res.filter(function (x) { return x.rec; }).map(function (x) { return x.sel + "._domainkey: " + x.rec; });
      if (ok.length === 2) { c.details.push("A CNAME does not prove signing is on. Confirm DKIM signing is enabled for the domain in the Defender portal."); return set(c, "ok", 1, "Both Microsoft 365 DKIM selectors (selector1, selector2) are published."); }
      if (ok.length === 1) { c.fix = "Publish the missing selector CNAME shown in the Defender portal so Microsoft 365 can rotate DKIM keys."; return set(c, "warn", 0.5, "Only " + ok[0].sel + " is published. Microsoft 365 needs both selectors to rotate keys."); }
      if (mx.parked && !expect) return set(c, "info", 1, "No Microsoft 365 DKIM selectors. Fine for a domain that sends no mail.");
      if (expect) { c.fix = "Enable DKIM for the domain in the Microsoft Defender portal and publish both selector CNAMEs it shows."; return set(c, "fail", 0, "The domain uses Microsoft 365 for mail, but selector1/selector2._domainkey are missing."); }
      c.details.push("Other mail providers use other selector names, which cannot be guessed from DNS alone.");
      return set(c, "info", 0.5, "No Microsoft 365 DKIM selectors found.");
    });
  }
  /* RFC 8461 section 4.1: an mx pattern is an exact host name or "*.suffix", where the wildcard stands for exactly one leftmost label. */
  function mxMatches(pattern, host) {
    pattern = String(pattern).toLowerCase().replace(/\.$/, ""); host = String(host).toLowerCase().replace(/\.$/, "");
    if (pattern.indexOf("*.") === 0) {
      var suffix = pattern.slice(1);                       // ".example.com"
      return host.length > suffix.length && host.slice(-suffix.length) === suffix && host.slice(0, -suffix.length).indexOf(".") < 0;
    }
    return pattern === host;
  }
  function judgePolicy(c, res, mx) {
    if (!res || res.error === "lookup-unavailable") { c.details.push("The policy file was not checked (the lookup service is not connected). Open https://mta-sts." + c.domain + "/.well-known/mta-sts.txt and confirm mode: enforce and mx: lines that match your MX."); return c; }
    if (!res.found) {
      var why = { "redirect": "the server redirects (clients must not follow redirects)", "bad-status": "the server answered HTTP " + (res.status || "error"), "not-public-or-missing": "the host mta-sts." + c.domain + " does not resolve to a public address", "unreachable": "the host could not be reached over HTTPS", "too-large": "the file is larger than 16 KB" }[res.error] || "it could not be fetched";
      c.fix = "Publish the policy at https://mta-sts." + c.domain + "/.well-known/mta-sts.txt (HTTPS, valid certificate, no redirect, text/plain).";
      return set(c, "warn", 0.2, "The _mta-sts record exists, but the policy file is not usable: " + why + ". Senders then ignore MTA-STS.");
    }
    var p = res.policy || { errors: ["empty"] };
    c.details.push("Policy file: mode " + (p.mode || "?") + ", max_age " + (p.maxAge === null || p.maxAge === undefined ? "?" : p.maxAge) + " s, " + (p.mx ? p.mx.length : 0) + " mx line(s).");
    if (res.contentType && res.contentType !== "text/plain") c.details.push("The policy is served as " + res.contentType + ". RFC 8461 requires text/plain, so strict senders may reject it.");
    if (p.errors && p.errors.length) { c.fix = "Fix the policy file: " + p.errors.join("; ") + "."; return set(c, "fail", 0.1, "The MTA-STS policy file is invalid (" + p.errors[0] + ")."); }
    var hosts = (mx.hosts || []).map(function (m) { return m.host; }).filter(Boolean);
    var missing = hosts.filter(function (h) { return !p.mx.some(function (pat) { return mxMatches(pat, h); }); });
    c.records = c.records.concat(["mode: " + p.mode].concat(p.mx.map(function (m) { return "mx: " + m; })));
    if (p.mode !== "none" && missing.length) { c.fix = "Add mx: lines that cover " + missing.join(", ") + " (or a matching wildcard) before you switch to enforce."; return set(c, p.mode === "enforce" ? "fail" : "warn", p.mode === "enforce" ? 0.2 : 0.5, "The policy's mx lines do not cover your MX host(s): " + missing.join(", ") + (p.mode === "enforce" ? ". In enforce mode senders may refuse to deliver." : ".")); }
    if (p.mode === "none") { c.fix = "Use mode: testing while you collect TLS-RPT reports, then mode: enforce."; return set(c, "warn", 0.4, "mode: none disables MTA-STS protection."); }
    if (p.mode === "testing") { c.fix = "After reviewing TLS-RPT reports without failures, change mode to enforce and update the id in the _mta-sts record."; return set(c, "warn", 0.7, "mode: testing reports problems but does not stop delivery to a wrong or unencrypted server."); }
    if (p.maxAge < 604800) c.details.push("max_age is short (" + p.maxAge + " s). A short value limits the protection; many deployments use at least one week once the policy is stable.");
    return set(c, "ok", 1, "MTA-STS is enforced: the policy file is valid and its mx lines cover your MX hosts.");
  }
  function checkMtaSts(resolve, d, mx, policyLookup) {
    var c = C("mtasts", "MTA-STS", "mail", 7);
    c.domain = d;
    c.links = [L.g_mtasts, L.learn_mtasts, L.rfc8461];
    return txt(resolve, "_mta-sts." + d).then(function (recs) {
      var r = recs.filter(function (x) { return /^v=STSv1(\s*;|\s*$)/i.test(x.trim()); });
      c.records = r;
      if (mx.parked) return set(c, "info", 1, "Not needed: the domain receives no mail (null MX).");
      if (!r.length) { c.fix = "Publish _mta-sts." + d + " TXT \"v=STSv1; id=<version>\" and host the policy file at https://mta-sts." + d + "/.well-known/mta-sts.txt (start with mode: testing)."; return set(c, "warn", 0, "No MTA-STS record. Sending servers are not told to require TLS when delivering to your MX."); }
      var t = tags(r[0]);
      if (r.length > 1 || !t.id) { c.fix = "Publish exactly one MTA-STS record with an id= value, and change the id whenever the policy changes."; return set(c, "warn", 0.5, r.length > 1 ? "More than one MTA-STS record." : "The MTA-STS record has no id= value."); }
      set(c, "ok", 1, "MTA-STS is announced (id=" + t.id + ").");
      if (!policyLookup) return judgePolicy(c, null, mx);
      return policyLookup(d).then(function (res) { return judgePolicy(c, res, mx); }, function () { return judgePolicy(c, { error: "lookup-unavailable" }, mx); });
    });
  }
  function checkTlsRpt(resolve, d, mx) {
    var c = C("tlsrpt", "TLS-RPT", "mail", 4);
    c.links = [L.g_mtasts, L.rfc8460];
    return txt(resolve, "_smtp._tls." + d).then(function (recs) {
      var r = recs.filter(function (x) { return /^v=TLSRPTv1(\s*;|\s*$)/i.test(x.trim()); });
      c.records = r;
      if (mx.parked) return set(c, "info", 1, "Not needed: the domain receives no mail (null MX).");
      if (!r.length) { c.fix = "Publish _smtp._tls." + d + " TXT \"v=TLSRPTv1; rua=mailto:<report address>\"."; return set(c, "warn", 0, "No TLS-RPT record. You get no reports when senders fail to set up TLS to your MX."); }
      if (!tags(r[0]).rua) { c.fix = "Add rua= with a mailbox or HTTPS endpoint for the reports."; return set(c, "warn", 0.5, "TLS-RPT record has no rua= destination."); }
      return set(c, "ok", 1, "TLS-RPT is published with a report destination.");
    });
  }
  /* Minimal DER reader: returns the RSA modulus size in bits from a base64 SubjectPublicKeyInfo, or null. */
  function rsaModulusBits(b64) {
    try {
      var bin = atob(b64.replace(/\s+/g, "")), b = []; for (var i = 0; i < bin.length; i++) b.push(bin.charCodeAt(i));
      var pos = 0;
      function len() { var l = b[pos++]; if (l < 128) return l; var n = l & 127, v = 0; while (n--) v = v * 256 + b[pos++]; return v; }
      if (b[pos++] !== 0x30) return null; len();                       // SPKI sequence
      if (b[pos++] !== 0x30) return null; var algLen = len(); pos += algLen;   // AlgorithmIdentifier
      if (b[pos++] !== 0x03) return null; len(); pos++;                // BIT STRING + unused-bits byte
      if (b[pos++] !== 0x30) return null; len();                       // RSAPublicKey sequence
      if (b[pos++] !== 0x02) return null; var nl = len();              // modulus INTEGER
      while (nl > 1 && b[pos] === 0) { pos++; nl--; }                  // strip sign padding
      return nl * 8 - (8 - (32 - Math.clz32(b[pos])));
    } catch (e) { return null; }
  }
  function normSelectors(input) {
    var out = [], seen = {};
    String(input || "").toLowerCase().split(/[\s,;]+/).forEach(function (x) {
      if (!x || seen[x] || out.length >= 5) return;
      if (/^[a-z0-9]([a-z0-9_-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9_-]{0,61}[a-z0-9])?){0,3}$/.test(x)) { seen[x] = true; out.push(x); }
    });
    return out;
  }
  function checkDkimCustom(resolve, d, selectors) {
    var c = C("dkimcustom", "DKIM (your selectors: " + selectors.join(", ") + ")", "mail", 0);
    c.links = [L.g_email, L.rfc8301, L.learn_dkim];
    return Promise.all(selectors.map(function (sel) {
      return txt(resolve, sel + "._domainkey." + d).then(function (recs) {
        var rec = recs.filter(function (r) { return /(^|;)\s*(v\s*=\s*DKIM1|p\s*=)/i.test(r); })[0];
        return { sel: sel, rec: rec };
      }, function () { return { sel: sel, rec: undefined, err: true }; });
    })).then(function (res) {
      var worst = "ok", score = 1, notes = [];
      function bad(level, sc, msg) { notes.push(msg); var rank = { ok: 0, info: 1, warn: 2, fail: 3 }; if (rank[level] > rank[worst]) worst = level; if (sc < score) score = sc; }
      res.forEach(function (x) {
        if (!x.rec) { bad("fail", 0, x.sel + ": no DKIM record found" + (x.err ? " (lookup failed)" : "") + "."); return; }
        c.records.push(x.sel + "._domainkey: " + x.rec.slice(0, 120) + (x.rec.length > 120 ? "…" : ""));
        var t = tags(x.rec), k = (t.k || "rsa").toLowerCase(), p = (t.p || "").replace(/\s+/g, "");
        if (!p) { bad("fail", 0, x.sel + ": the key is empty (p=), which means it has been revoked."); return; }
        if (k === "rsa") {
          var bits = rsaModulusBits(p);
          if (bits === null) bad("warn", 0.6, x.sel + ": the RSA key could not be parsed, check the record for copy errors.");
          else if (bits < 1024) bad("fail", 0, x.sel + ": RSA key of " + bits + " bits is too weak (RFC 8301: verifiers must not accept keys below 1024 bits).");
          else if (bits < 2048) bad("warn", 0.6, x.sel + ": RSA key of " + bits + " bits. RFC 8301 recommends signers use at least 2048 bits.");
          else c.details.push(x.sel + ": RSA " + bits + " bits.");
        } else if (k === "ed25519") c.details.push(x.sel + ": Ed25519 key. Some receivers do not verify Ed25519 signatures yet, so keep an RSA signature as well.");
        else bad("warn", 0.6, x.sel + ": unknown key type k=" + k + ".");
        if (/(^|:)y(:|$)/.test((t.t || "").toLowerCase())) bad("warn", 0.7, x.sel + ": t=y marks the domain as testing DKIM, so receivers may ignore failures.");
        if (t.s && !/(^|:)(email|\*)(:|$)/i.test(t.s)) bad("warn", 0.7, x.sel + ": the key is restricted to service type s=" + t.s + ", so it does not apply to email.");
      });
      c.details = notes.concat(c.details);
      if (worst === "ok") return set(c, "ok", null, selectors.length === 1 ? "The selector publishes a valid DKIM key." : "All " + selectors.length + " selectors publish valid DKIM keys.");
      c.fix = worst === "fail" ? "Publish (or fix) the DKIM key at selector._domainkey." + d + " with your mail provider's record, and use at least a 2048-bit RSA key." : "Rotate to a 2048-bit RSA key and remove t=y once signing is verified.";
      return set(c, worst, null, worst === "fail" ? "At least one selector has no usable DKIM key." : "The DKIM key works but should be improved.");
    });
  }
  function checkBimi(resolve, d, dmarc) {
    var c = C("bimi", "BIMI (brand logo, optional)", "mail", 0);
    c.links = [L.g_mtasts, L.bimi];
    return txt(resolve, "default._bimi." + d).then(function (recs) {
      var r = recs.filter(function (x) { return /^v=BIMI1/i.test(x.trim()); });
      c.records = r;
      var enforced = /p=(quarantine|reject)/i.test((dmarc.records || [])[0] || "");
      if (r.length) { c.details.push("BIMI requires DMARC at quarantine or reject. A verified mark certificate (VMC/CMC) is referenced with a=."); return set(c, "ok", null, "A BIMI record is published."); }
      return set(c, "info", null, "No BIMI record. BIMI is optional and only shows a logo when DMARC is enforced" + (enforced ? "." : " (this domain's DMARC is not enforced yet)."));
    });
  }
  function checkCaa(resolve, d) {
    var c = C("caa", "CAA (which CAs may issue certificates)", "dns", 4);
    c.links = [L.g_dnssec, L.rfc8659, L.website];
    return resolve(d, "CAA").then(function (r) {
      c.records = r.answers;
      if (!r.answers.length) { c.fix = "Publish CAA records that name the certificate authorities you use (and iodef for reports, optional)."; return set(c, "warn", 0.3, "No CAA record on " + d + ": any public CA may issue certificates for it."); }
      return set(c, "ok", 1, r.answers.length + " CAA record(s) restrict which CAs may issue certificates.");
    });
  }
  function checkDnssec(mxLike) {
    var c = C("dnssec", "DNSSEC", "dns", 4);
    c.links = [L.g_dnssec, L.rfc4033];
    if (mxLike.ad) return set(c, "ok", 1, "Answers are DNSSEC-validated (AD flag set by the resolver).");
    c.fix = "If your DNS host supports DNSSEC, sign the zone and add the DS record at the registrar.";
    return set(c, "info", 0.3, "Answers are not DNSSEC-validated: the zone is unsigned or the chain is incomplete.");
  }

  /* ---------- Microsoft 365 DNS ---------- */
  function presence(resolve, d, id, title, name, type, expect, why, fix, links, weightIfM365) {
    var c = C(id, title, "m365", 0);
    c.links = links || [L.learn_dns];
    var p = type === "SRV" ? resolve(name, "SRV").then(function (r) { return r.answers; }) : cname(resolve, name);
    return p.then(function (ans) {
      c.records = ans;
      c.present = ans.length > 0;
      if (ans.length) return set(c, "ok", null, "Published: " + ans.join(", ") + ".");
      if (expect) { c.fix = fix; c.weight = weightIfM365 || 0; c.score = c.weight ? 0.3 : null; return set(c, "warn", c.score, "Not found. " + why); }
      return set(c, "info", null, "Not found. " + why);
    });
  }

  /* ---------- Entra ---------- */
  function checkEntra(fetchFn, d, m365dns) {
    var c = C("entra", "Microsoft Entra tenant for this domain", "entra", 0);
    c.links = [L.g_ca, L.g_mfa, L.g_consent, L.learn_domains, L.consent];
    return fetchFn("https://login.microsoftonline.com/" + encodeURIComponent(d) + "/.well-known/openid-configuration", { credentials: "omit", referrerPolicy: "no-referrer", cache: "no-store" })
      .then(function (r) { return r.json().then(function (j) { return { status: r.status, j: j }; }); })
      .then(function (x) {
        if (x.j && x.j.token_endpoint) {
          var m = String(x.j.issuer || x.j.token_endpoint).match(/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i);
          c.tenant = m ? m[0] : null;
          c.records = [c.tenant ? "Tenant ID: " + c.tenant : "Tenant found"].concat(x.j.tenant_region_scope ? ["Tenant region scope: " + x.j.tenant_region_scope] : []);
          c.details.push("The tenant ID is public information for any verified domain. It is shown so you can confirm the domain is linked to the tenant you expect.");
          c.details.push("Whether the domain is managed or federated, and which sign-in settings apply, is not checked here. Review that in the Entra admin center.");
          return set(c, "ok", null, "The domain is registered in a Microsoft Entra tenant.");
        }
        if (m365dns) { c.fix = "If this domain should be in your tenant, add and verify it under Entra ID > Domain names."; return set(c, "warn", null, "Microsoft 365 DNS records exist, but no Entra tenant was found for this exact domain."); }
        return set(c, "info", null, "No Microsoft Entra tenant is registered for this domain.");
      })
      .catch(function () { return set(c, "info", null, "The Entra discovery endpoint could not be reached from this browser."); });
  }

  function grade(score) { return score >= 90 ? "A" : score >= 75 ? "B" : score >= 60 ? "C" : score >= 40 ? "D" : "F"; }

  function run(domain, resolve, fetchFn, opts) {
    opts = opts || {};
    var selectors = normSelectors(opts.selectors);
    var d = normDomain(domain);
    if (!d) return Promise.reject(new Error("That doesn't look like a public domain name. Type something like contoso.com."));
    return checkMx(resolve, d).then(function (mx) {
      if (mx.nx) return { domain: d, nx: true, checks: [mx], score: 0, grade: "F", generated: new Date().toISOString() };
      return Promise.all([checkSpf(resolve, d, mx), checkDmarc(resolve, d)]).then(function (a) {
        var spf = a[0], dmarc = a[1];
        var m365mail = mx.m365 || spf.includesM365;
        return Promise.all([
          checkDkim(resolve, d, mx, spf), checkMtaSts(resolve, d, mx, opts.policyLookup), checkTlsRpt(resolve, d, mx), checkCaa(resolve, d),
          presence(resolve, d, "autodiscover", "Autodiscover (Outlook)", "autodiscover." + d, "CNAME", m365mail, "Outlook clients use autodiscover." + d + " to find Exchange Online.", "Add CNAME autodiscover -> autodiscover.outlook.com if the domain uses Exchange Online.", [L.g_dns, L.learn_dns, L.autodiscover]),
          presence(resolve, d, "enrollment", "Intune enrollment (enterpriseenrollment)", "enterpriseenrollment." + d, "CNAME", false, "Needed only if users enroll Windows devices with this domain; without it they must type the enrollment server address.", "Add CNAME enterpriseenrollment -> enterpriseenrollment-s.manage.microsoft.com.", [L.g_dns, L.learn_dns, L.autopilot]),
          presence(resolve, d, "registration", "Device registration (enterpriseregistration)", "enterpriseregistration." + d, "CNAME", false, "Used for Microsoft Entra device registration with this domain.", "Add CNAME enterpriseregistration -> enterpriseregistration.windows.net.", [L.g_dns, L.learn_dns, L.autopilot]),
          presence(resolve, d, "lyncdiscover", "Teams / Skype lyncdiscover", "lyncdiscover." + d, "CNAME", false, "Used by Teams and Skype for Business clients to find the service.", "Add CNAME lyncdiscover -> webdir.online.lync.com if you use Teams with this domain.", [L.g_dns, L.learn_dns]),
          presence(resolve, d, "sip", "Teams / Skype sip", "sip." + d, "CNAME", false, "Used by Skype for Business clients.", "Add CNAME sip -> sipdir.online.lync.com if needed.", [L.g_dns, L.learn_dns]),
          presence(resolve, d, "siptls", "Teams / Skype _sip._tls (SRV)", "_sip._tls." + d, "SRV", false, "SRV record for Skype for Business federation/clients.", "Add SRV _sip._tls -> sipdir.online.lync.com:443 if needed.", [L.g_dns, L.learn_dns]),
          presence(resolve, d, "sipfed", "Teams / Skype _sipfederationtls._tcp (SRV)", "_sipfederationtls._tcp." + d, "SRV", false, "SRV record for federation.", "Add SRV _sipfederationtls._tcp -> sipfed.online.lync.com:5061 if needed.", [L.g_dns, L.learn_dns])
        ]).then(function (b) {
          return Promise.all([checkBimi(resolve, d, dmarc), selectors.length ? checkDkimCustom(resolve, d, selectors) : Promise.resolve(null)]).then(function (x2) {
            var bimi = x2[0], dkimc = x2[1];
            if (dkimc && dkimc.status === "ok" && b[0].status === "info") { b[0].status = "ok"; b[0].score = 1; b[0].summary = "DKIM keys are published for the selector(s) you entered. The Microsoft 365 selectors were not found, which is fine if another provider signs your mail."; }
            var m365dns = m365mail || b.slice(4).some(function (c) { return c.present; });
            return checkEntra(fetchFn, d, m365dns).then(function (entra) {
              var dnssec = checkDnssec(mx);
              var checks = [mx, spf, dmarc, b[0]].concat(dkimc ? [dkimc] : [], [b[1], b[2], bimi, b[3], dnssec], b.slice(4), [entra]);
              var wsum = 0, ssum = 0;
              checks.forEach(function (c) { if (c.weight && c.score !== null) { wsum += c.weight; ssum += c.weight * c.score; } });
              var score = wsum ? Math.round(100 * ssum / wsum) : 0;
              var counts = { ok: 0, warn: 0, fail: 0, info: 0 };
              checks.forEach(function (c) { counts[c.status]++; });
              return { domain: d, parked: mx.parked, m365: m365mail, m365dns: m365dns, checks: checks, score: score, grade: grade(score), counts: counts, generated: new Date().toISOString() };
            });
          });
        });
      });
    });
  }

  var API = { normSelectors: normSelectors, mxMatches: mxMatches, rsaModulusBits: rsaModulusBits, normDomain: normDomain, txtJoin: txtJoin, makeResolver: makeResolver, run: run, grade: grade, LINKS: L };
  if (typeof module !== "undefined" && module.exports) { module.exports = API; return; }
  root.TRSecurityCheck = API;

  /* ================= UI ================= */
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; }
  var LABEL = { ok: "Pass", warn: "Improve", fail: "Fail", info: "Info" };
  var GROUPS = [["mail", "Email authentication and transport"], ["dns", "DNS and certificates"], ["m365", "Microsoft 365 DNS records"], ["entra", "Microsoft Entra"]];
  var REL = (document.currentScript && document.currentScript.getAttribute("data-rel")) || "../../";
  var ENDPOINT = (document.currentScript && document.currentScript.getAttribute("data-endpoint")) || "";
  var SITEKEY = (document.currentScript && document.currentScript.getAttribute("data-sitekey")) || "";
  var EMAIL_ON = (document.currentScript && document.currentScript.getAttribute("data-email")) === "1";   /* feature flag: "Email me this report" */
  var NEXT = [L.g_ca, L.g_mfa, L.g_pim, L.g_consent, L.g_compliance, L.g_laps, L.g_sync, L.g_audit, L.g_defender, L.t_web, L.t_sa];   /* "where to go next" guides for an Entra/Intune admin */
  var last = null, runs = [];
  function linkHref(u) { return /^https?:/.test(u) ? u : REL + u; }

  function render(rep) {
    var out = document.getElementById("sc-out");
    out.textContent = "";
    if (rep.nx) { out.appendChild(el("p", "sc-err", "The domain " + rep.domain + " does not exist (NXDOMAIN).")); return; }
    var sum = el("div", "mdc-sum");
    var g = el("p", "mdc-grade mdc-g-" + rep.grade.toLowerCase(), rep.grade); g.setAttribute("aria-label", "Grade " + rep.grade);
    sum.appendChild(g);
    var t = el("div");
    t.appendChild(el("h2", "", "Report for " + rep.domain));
    t.appendChild(el("p", "", "Score " + rep.score + "/100 · " + rep.counts.ok + " pass · " + rep.counts.warn + " improve · " + rep.counts.fail + " fail · " + rep.counts.info + " info"));
    t.appendChild(el("p", "fine", "Generated " + rep.generated.replace("T", " ").slice(0, 16) + " UTC. The score covers mail, DNS and certificate checks only; Microsoft 365 records and Entra are informational."));
    sum.appendChild(t);
    out.appendChild(sum);
    var bar = el("div", "mdc-bar sc-actions");
    var dl = el("button", "btn", "Download report (HTML)"); dl.type = "button";
    var pr = el("button", "btn", "Save as PDF / print"); pr.type = "button";
    var em = el("button", "btn p", "Email me this report"); em.type = "button";
    dl.addEventListener("click", function () { downloadHtml(rep); });
    pr.addEventListener("click", function () { window.print(); });
    em.addEventListener("click", function () { var f = document.getElementById("sc-mail"); f.hidden = false; f.scrollIntoView({ behavior: "smooth", block: "start" }); document.getElementById("sc-email").focus(); });
    bar.appendChild(dl); bar.appendChild(pr); if (EMAIL_ON) bar.appendChild(em);
    out.appendChild(bar);
    GROUPS.forEach(function (grp) {
      var cs = rep.checks.filter(function (c) { return c.group === grp[0]; });
      if (!cs.length) return;
      out.appendChild(el("h3", "sc-group", grp[1]));
      cs.forEach(function (c) {
        var box = el("section", "mdc-c mdc-" + c.status);
        var h = el("h4"); h.appendChild(el("span", "mdc-pill", LABEL[c.status])); h.appendChild(document.createTextNode(" " + c.title));
        if (c.weight && c.score !== null) h.appendChild(el("span", "sc-pts", Math.round(c.weight * c.score) + "/" + c.weight + " pts"));
        box.appendChild(h);
        box.appendChild(el("p", "", c.summary));
        if (c.details.length) { var ul = el("ul"); c.details.forEach(function (x) { ul.appendChild(el("li", "", x)); }); box.appendChild(ul); }
        if (c.records && c.records.length) box.appendChild(el("pre", "mdc-rec", c.records.join("\n")));
        if (c.fix && (c.status === "warn" || c.status === "fail")) { var f = el("p", "sc-fix"); f.appendChild(el("strong", "", "What to do: ")); f.appendChild(document.createTextNode(c.fix)); box.appendChild(f); }
        if (c.links.length) { var p = el("p", "mdc-links"); c.links.forEach(function (l, i) { if (i) p.appendChild(document.createTextNode(" · ")); var a = el("a", "", l.t); a.href = linkHref(l.u); if (/^https?:/.test(l.u)) a.rel = "noopener"; p.appendChild(a); }); box.appendChild(p); }
        out.appendChild(box);
      });
    });
    out.appendChild(el("p", "fine", "Only public DNS records and the public Entra discovery document are read. No mail is sent to the checked domain and no server is probed. DNS changes can take time to propagate. Verify findings against the linked sources before changing production DNS. Provided as is, without warranty."));
    var nx = el("section", "sc-next"); nx.appendChild(el("h3", "", "Where to go next"));
    nx.appendChild(el("p", "", "The public records above are one layer. These guides cover the tenant settings that a public check cannot see:"));
    var nul = el("ul"); NEXT.forEach(function (l) { var li = el("li"), a = el("a", "", l.t); a.href = linkHref(l.u); li.appendChild(a); nul.appendChild(li); }); nx.appendChild(nul); out.appendChild(nx);
    var mailBox = document.getElementById("sc-mail"); if (mailBox) mailBox.hidden = true;
    out.focus();
  }

  function esc(s) { return String(s).replace(/[&<>"']/g, function (ch) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]; }); }
  function reportHtml(rep) {
    var h = "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>Security check report: " + esc(rep.domain) + "</title>"
      + "<style>body{font:15px/1.5 system-ui,sans-serif;max-width:860px;margin:24px auto;padding:0 16px;color:#1b2233}h1{margin-bottom:4px}.g{display:inline-block;padding:6px 14px;border-radius:10px;background:#1b2233;color:#fff;font-weight:800;font-size:1.6rem}section{border:1px solid #d9deea;border-left:4px solid #9aa4bd;border-radius:8px;padding:10px 14px;margin:10px 0}section.ok{border-left-color:#1f8a4c}section.warn{border-left-color:#c98a00}section.fail{border-left-color:#c8322b}.pill{font-size:.72rem;font-weight:700;text-transform:uppercase;margin-right:6px}pre{background:#0b1224;color:#dfe6ff;padding:8px 10px;border-radius:6px;white-space:pre-wrap;word-break:break-all;font-size:.82rem}.fine{color:#555;font-size:.85rem}</style></head><body>";
    h += "<p class=\"fine\">Tenant Recipes · automated security check (prototype)</p><h1>Report for " + esc(rep.domain) + "</h1><p><span class=\"g\">" + esc(rep.grade) + "</span> &nbsp; Score " + rep.score + "/100 · " + rep.counts.ok + " pass · " + rep.counts.warn + " improve · " + rep.counts.fail + " fail · " + rep.counts.info + " info</p><p class=\"fine\">Generated " + esc(rep.generated) + "</p>";
    GROUPS.forEach(function (grp) {
      var cs = rep.checks.filter(function (c) { return c.group === grp[0]; });
      if (!cs.length) return;
      h += "<h2>" + esc(grp[1]) + "</h2>";
      cs.forEach(function (c) {
        h += "<section class=\"" + c.status + "\"><h3><span class=\"pill\">" + LABEL[c.status] + "</span>" + esc(c.title) + "</h3><p>" + esc(c.summary) + "</p>";
        if (c.details.length) h += "<ul>" + c.details.map(function (x) { return "<li>" + esc(x) + "</li>"; }).join("") + "</ul>";
        if (c.records && c.records.length) h += "<pre>" + esc(c.records.join("\n")) + "</pre>";
        if (c.fix && (c.status === "warn" || c.status === "fail")) h += "<p><strong>What to do:</strong> " + esc(c.fix) + "</p>";
        if (c.links.length) h += "<p>" + c.links.map(function (l) { var u = /^https?:/.test(l.u) ? l.u : "https://tenantrecipes.com/" + l.u; return "<a href=\"" + esc(u) + "\">" + esc(l.t) + "</a>"; }).join(" · ") + "</p>";
        h += "</section>";
      });
    });
    h += "<h2>Where to go next</h2><ul>" + NEXT.map(function (l) { return "<li><a href=\"https://tenantrecipes.com/" + esc(l.u) + "\">" + esc(l.t) + "</a></li>"; }).join("") + "</ul>";
    h += "<p class=\"fine\">Only public DNS records and the public Entra discovery document were read. Verify findings against the linked sources before changing production DNS. Provided as is, without warranty. https://tenantrecipes.com/</p></body></html>";
    return h;
  }
  function downloadHtml(rep) {
    var blob = new Blob([reportHtml(rep)], { type: "text/html;charset=utf-8" });
    var a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "security-check-" + rep.domain + ".html";
    document.body.appendChild(a); a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  }

  /* compact payload for e-mail: only ids, statuses and short text; the Worker re-renders it */
  function payload(rep) {
    return { domain: rep.domain, score: rep.score, grade: rep.grade, generated: rep.generated,
      checks: rep.checks.map(function (c) { return { id: c.id, title: c.title, status: c.status, summary: String(c.summary).slice(0, 300), fix: String(c.fix || "").slice(0, 300) }; }) };
  }

  function initMail() {
    var form = document.getElementById("sc-mail-form"); if (!form) return;
    var status = document.getElementById("sc-mail-status");
    var widget = null;
    if (ENDPOINT) window.fetch(ENDPOINT.replace(/\/$/, "") + "/api/report-status", { credentials: "omit", referrerPolicy: "no-referrer" })
      .then(function (r) { return r.json(); }).then(function (j) { var n = document.getElementById("sc-stub"); if (n && j && j.stub === true) n.hidden = false; }).catch(function () {});
    function loadTurnstile() {
      if (!SITEKEY || widget !== null) return;
      var s = document.createElement("script"); s.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit"; s.async = true;
      s.onload = function () { widget = window.turnstile.render("#sc-turnstile", { sitekey: SITEKEY, action: "report" }); };
      document.head.appendChild(s);
    }
    document.getElementById("sc-mail").addEventListener("focusin", loadTurnstile, { once: true });
    document.getElementById("sc-mail").addEventListener("pointerdown", loadTurnstile, { once: true });
    document.addEventListener("click", function (ev) { if (ev.target && ev.target.closest && ev.target.closest(".sc-actions .btn.p")) loadTurnstile(); });
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      if (!last) { status.textContent = "Run a check first."; return; }
      var email = document.getElementById("sc-email").value.trim();
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) { status.textContent = "Enter a valid email address."; return; }
      var body = { email: email, newsletter: document.getElementById("sc-newsletter").checked === true, report: payload(last),
        website: form.elements.website ? form.elements.website.value : "",
        turnstile: (window.turnstile && widget !== null) ? window.turnstile.getResponse(widget) : "" };
      if (!ENDPOINT) { status.textContent = "Prototype: the email service is not connected, so nothing was sent."; return; }
      status.textContent = "Sending request…";
      fetch(ENDPOINT.replace(/\/$/, "") + "/api/report-request", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body), credentials: "omit", referrerPolicy: "no-referrer" })
        .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
        .then(function (x) {
          if (x.ok && x.j.ok) status.textContent = (x.j.stub ? "Prototype (stub): the request passed all checks, but no email is sent yet. " : "Check your inbox: ") + (x.j.message || "Confirm via the link in the email to receive the report.");
          else status.textContent = "The request could not be processed (" + (x.j.error || "error") + ").";
          if (x.ok && x.j.ok && x.j.confirmUrl && /^http:\/\/(localhost|127\.0\.0\.1)[:/]/.test(x.j.confirmUrl)) {
            var a = el("a", "", " Open the local confirmation link (preview only)"); a.href = x.j.confirmUrl; a.target = "_blank"; a.rel = "noopener"; status.appendChild(a);
          }
          if (window.turnstile && widget !== null) window.turnstile.reset(widget);
        })
        .catch(function () { status.textContent = "The email service could not be reached."; });
    });
  }

  function init() {
    var form = document.getElementById("sc-form"); if (!form) return;
    var input = document.getElementById("sc-domain"), err = document.getElementById("sc-error"), btn = form.querySelector("button[type=submit]");
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      err.hidden = true;
      var d = normDomain(input.value);
      if (!d) { err.textContent = "That doesn't look like a public domain name. Type something like contoso.com."; err.hidden = false; return; }
      var now = Date.now(); runs = runs.filter(function (t) { return now - t < 60000; });
      if (runs.length >= 6) { err.textContent = "Too many checks in a short time. Please wait a minute."; err.hidden = false; return; }
      runs.push(now);
      btn.disabled = true; btn.textContent = "Checking…";
      var selInput = document.getElementById("sc-selectors");
      var lookup = ENDPOINT ? function (dom) {
        return window.fetch(ENDPOINT.replace(/\/$/, "") + "/api/mta-sts?domain=" + encodeURIComponent(dom), { credentials: "omit", referrerPolicy: "no-referrer", cache: "no-store" })
          .then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error("lookup " + r.status); return j; }); });
      } : null;
      run(d, makeResolver(window.fetch.bind(window)), window.fetch.bind(window), { selectors: selInput ? selInput.value : "", policyLookup: lookup }).then(function (rep) { last = rep.nx ? null : rep; render(rep); })
        .catch(function (e) { err.textContent = "The check failed: " + e.message; err.hidden = false; })
        .then(function () { btn.disabled = false; btn.textContent = "Run check"; });
    });
    initMail();
    var qs = /[?&]selectors=([^&]+)/.exec(location.search); if (qs && document.getElementById("sc-selectors")) document.getElementById("sc-selectors").value = decodeURIComponent(qs[1]);
    var q = /[?&]domain=([^&]+)/.exec(location.search);   // convenience for previews only; the value is validated
    if (q) { var dd = normDomain(decodeURIComponent(q[1])); if (dd) { input.value = dd; form.requestSubmit ? form.requestSubmit() : btn.click(); } }
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})(typeof window !== "undefined" ? window : globalThis);
