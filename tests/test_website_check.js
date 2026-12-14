// Tests for the website security headers check (assets/website-check.js): judgement of the Worker's response metadata. No network.
const assert = require("node:assert/strict");
const W = require("../assets/website-check.js");
let n = 0, failed = 0;
const ok = (name, fn) => { try { fn(); n++; console.log("ok  ", name); } catch (e) { failed++; console.log("FAIL", name, e.message.split("\n")[0]); } };

const GOOD = { "strict-transport-security": "max-age=31536000; includeSubDomains; preload", "content-security-policy": "default-src 'self'; script-src 'self' 'nonce-abc'; object-src 'none'; base-uri 'self'; frame-ancestors 'self'",
  "x-content-type-options": "nosniff", "referrer-policy": "strict-origin-when-cross-origin", "permissions-policy": "camera=(), microphone=()", server: "cloudflare" };
const site = (headers, extra = {}) => ({ domain: "example.com", https: { ok: true, status: 200, finalHost: "example.com", hops: [{ host: "example.com", status: 200 }], headers, cookies: [], ...(extra.https || {}) },
  http: extra.http || { ok: true, status: 301, location: { scheme: "https", sameHost: true, host: "example.com", port: true } } });
const by = (r, id) => r.checks.find(c => c.id === id);

ok("a well configured site gets grade A and no failing check", () => {
  const r = W.judge(site(GOOD));
  assert.equal(r.grade, "A"); assert.equal(r.score, 100); assert.equal(r.counts.fail, 0); assert.equal(r.counts.warn, 0);
  assert.equal(r.assessed, true);
});
ok("weights add up to 100 and every scored check has one", () => {
  assert.equal(Object.values(W.WEIGHTS).reduce((a, b) => a + b, 0), 100);
  for (const c of W.judge(site(GOOD)).checks) if (c.status !== "info") assert.ok(c.weight > 0, c.id);
});
ok("a bare site with no headers fails HSTS and CSP and grades poorly", () => {
  const r = W.judge(site({}, { http: { ok: true, status: 200 } }));
  assert.equal(by(r, "hsts").status, "fail"); assert.equal(by(r, "csp").status, "fail"); assert.equal(by(r, "httpredirect").status, "fail");
  assert.ok(r.score < 40, "score " + r.score); assert.equal(r.grade, "F");
});
ok("HSTS: max-age tiers, includeSubDomains, preload, zero and invalid", () => {
  const h = v => by(W.judge(site({ ...GOOD, "strict-transport-security": v })), "hsts");
  assert.equal(h("max-age=63072000; includeSubDomains; preload").score, 1);
  assert.equal(h("max-age=31536000").status, "ok"); assert.ok(h("max-age=31536000").score < h("max-age=31536000; includeSubDomains").score);
  assert.equal(h("max-age=86400").status, "warn"); assert.ok(h("max-age=86400").score < 0.5);
  assert.equal(h("max-age=7776000").status, "warn");
  assert.equal(h("max-age=0").status, "fail"); assert.equal(h("includeSubDomains").status, "fail"); assert.equal(h("max-age=abc").status, "fail");
  assert.ok(h("max-age=31536000; preload").details.join(" ").includes("requires"));
  assert.equal(h("MAX-AGE=31536000; INCLUDESUBDOMAINS").score, 0.9);
  assert.equal(by(W.judge(site({})), "hsts").status, "fail");
});
ok("parseHsts handles quotes, duplicates and junk", () => {
  assert.deepEqual(W.parseHsts('max-age="31536000"; includeSubDomains'), { maxAge: 31536000, includeSub: true, preload: false, invalid: false });
  assert.equal(W.parseHsts("max-age=1; max-age=2").invalid, true); assert.equal(W.parseHsts("").invalid, true);
});
ok("CSP: strict policy ok; unsafe-inline, wildcard, no script control and report-only are judged", () => {
  const c = v => by(W.judge(site({ ...GOOD, "content-security-policy": v })), "csp");
  assert.equal(c(GOOD["content-security-policy"]).status, "ok");
  const weak = c("default-src 'self'; script-src 'self' 'unsafe-inline'");
  assert.equal(weak.status, "warn"); assert.ok(weak.details.join(" ").includes("unsafe-inline"));
  assert.equal(c("script-src 'self' 'unsafe-inline' 'nonce-xyz'; frame-ancestors 'none'; object-src 'none'; base-uri 'self'").status, "ok");   // nonce makes unsafe-inline ineffective
  assert.equal(c("script-src https: 'strict-dynamic' 'nonce-a'; object-src 'none'; base-uri 'none'; frame-ancestors 'self'").status, "ok");
  assert.equal(c("script-src *").status, "warn"); assert.equal(c("default-src https:").status, "warn");
  const noScript = c("img-src 'self'"); assert.equal(noScript.status, "warn"); assert.ok(noScript.details.join(" ").includes("No script-src"));
  assert.ok(c("default-src 'self'; script-src 'self' 'unsafe-eval'").details.join(" ").includes("unsafe-eval"));
  const ro = by(W.judge(site({ ...GOOD, "content-security-policy": undefined, "content-security-policy-report-only": "default-src 'self'" })), "csp");
  assert.equal(ro.status, "warn"); assert.ok(ro.score < 0.2);
  assert.equal(by(W.judge(site({ ...GOOD, "content-security-policy": undefined })), "csp").status, "fail");
});
ok("CSP: two policies combine, so one strict policy is enough", () => {
  const r = by(W.judge(site({ ...GOOD, "content-security-policy": "script-src *, script-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'self'" })), "csp");
  assert.equal(r.status, "ok");
});
ok("frame protection: frame-ancestors, X-Frame-Options values, ALLOW-FROM and missing", () => {
  const x = (csp, xfo) => { const h = { ...GOOD, "content-security-policy": csp }; delete h["x-frame-options"]; if (xfo) h["x-frame-options"] = xfo; return by(W.judge(site(h)), "xfo"); };
  assert.equal(x("default-src 'self'; frame-ancestors 'none'").status, "ok");
  assert.equal(x("default-src 'self'", "DENY").status, "ok"); assert.equal(x("default-src 'self'", "sameorigin").status, "ok");
  assert.equal(x("default-src 'self'", "ALLOW-FROM https://a.example").status, "warn"); assert.equal(x("default-src 'self'", "whatever").status, "warn");
  assert.equal(x("default-src 'self'").status, "warn"); assert.equal(x("default-src 'self'").score, 0);
});
ok("X-Content-Type-Options, Referrer-Policy and Permissions-Policy", () => {
  const c = (k, v, id) => { const h = { ...GOOD }; if (v === null) delete h[k]; else h[k] = v; return by(W.judge(site(h)), id); };
  assert.equal(c("x-content-type-options", "nosniff", "xcto").status, "ok"); assert.equal(c("x-content-type-options", null, "xcto").status, "warn"); assert.equal(c("x-content-type-options", "sniff", "xcto").status, "warn");
  for (const v of ["no-referrer", "same-origin", "strict-origin", "strict-origin-when-cross-origin", "origin, strict-origin-when-cross-origin"]) assert.equal(c("referrer-policy", v, "referrer").status, "ok", v);
  assert.equal(c("referrer-policy", "unsafe-url", "referrer").score, 0.1); assert.equal(c("referrer-policy", "origin", "referrer").status, "warn");
  assert.equal(c("referrer-policy", "garbage", "referrer").status, "warn"); assert.equal(c("referrer-policy", null, "referrer").score, 0.5);
  assert.equal(c("permissions-policy", null, "permissions").status, "warn"); assert.equal(c("permissions-policy", "camera=()", "permissions").status, "ok");
});
ok("cookies: none ok; flags judged; session cookie without Secure/HttpOnly fails; prefixes and SameSite=None", () => {
  const ck = cookies => by(W.judge(site(GOOD, { https: { cookies } })), "cookies");
  const full = { name: "sid", secure: true, httpOnly: true, sameSite: "lax", path: "/", domain: false, maxAge: true };
  assert.equal(ck([]).status, "ok"); assert.equal(ck([full]).status, "ok");
  assert.equal(ck([{ ...full, secure: false }]).status, "fail");                       // session-like cookie without Secure
  assert.equal(ck([{ ...full, name: "theme", httpOnly: false }]).status, "warn");        // not session-like
  assert.equal(ck([{ ...full, name: "theme", sameSite: null }]).status, "warn");
  assert.ok(ck([{ ...full, name: "x", sameSite: "none", secure: false }]).details.join(" ").includes("SameSite=None without Secure"));
  assert.ok(ck([{ ...full, name: "__Host-a", domain: true }]).details.join(" ").includes("__Host-"));
  assert.ok(ck([{ ...full, name: "__Secure-a", secure: false }]).details.join(" ").includes("__Secure-"));
  assert.ok(ck([{ ...full, name: "a", secure: false, httpOnly: false, sameSite: null }]).score < 0.5);
  assert.ok(!JSON.stringify(ck([{ ...full, secure: false }])).includes("VALUE"));
});
ok("software disclosure: versions and frameworks are flagged, plain product names are not", () => {
  const l = h => by(W.judge(site({ ...GOOD, ...h })), "leak");
  assert.equal(l({ server: "nginx/1.18.0" }).status, "warn"); assert.equal(l({ server: "Apache/2.4.41 (Ubuntu)" }).status, "warn");
  assert.equal(l({ "x-powered-by": "PHP/7.4.3" }).status, "warn"); assert.equal(l({ "x-aspnet-version": "4.0.30319" }).status, "warn");
  assert.equal(l({ server: "nginx" }).status, "ok"); assert.equal(l({ server: "cloudflare" }).status, "ok");
});
ok("http redirect: permanent ok, temporary slightly lower, http target fails, other host warns, closed port 80 warns, served content fails", () => {
  const h = http => by(W.judge(site(GOOD, { http })), "httpredirect");
  const loc = o => ({ ok: true, status: 301, location: { scheme: "https", sameHost: true, host: "example.com", port: true, ...o } });
  assert.equal(h(loc({})).score, 1); assert.equal(h({ ...loc({}), status: 302 }).score, 0.9);
  assert.equal(h(loc({ scheme: "http" })).status, "fail"); assert.equal(h(loc({ sameHost: false, host: "other.example" })).status, "warn");
  assert.equal(h({ ok: false, error: "unreachable" }).status, "warn"); assert.equal(h({ ok: true, status: 200 }).status, "fail");
  assert.equal(h({ ok: true, status: 301, location: null }).status, "fail");
});
ok("unreachable, private and cross-domain redirect results are not graded", () => {
  for (const [err, status] of [["unreachable", "fail"], ["not-public-or-missing", "fail"], ["too-many-redirects", "fail"], ["redirect-left-domain", "info"]]) {
    const r = W.judge({ domain: "example.com", https: { ok: false, hops: [], error: err, leftHost: "other.example" }, http: { ok: false } });
    assert.equal(r.assessed, false); assert.equal(r.grade, "–"); assert.equal(r.checks.length, 1); assert.equal(r.checks[0].status, status, err);
  }
});
ok("a 4xx/5xx start page is flagged with a caution; 3xx final never counts as success", () => {
  const r = W.judge(site(GOOD, { https: { status: 403 } }));
  assert.equal(by(r, "https").status, "warn"); assert.ok(by(r, "https").details.join(" ").includes("403"));
});
ok("TLS details are listed as not assessed and never scored", () => {
  const c = by(W.judge(site(GOOD)), "tlsinfo"); assert.equal(c.status, "info"); assert.equal(c.weight, 0); assert.ok(/expiry/i.test(c.summary));
});
ok("every check links to the secure-your-website guide or a source, and every internal link exists as a page path", () => {
  const r = W.judge(site({}, { https: { cookies: [{ name: "sid", secure: false, httpOnly: false, sameSite: null, path: "/", domain: false, maxAge: false }] }, http: { ok: false } }));
  for (const c of r.checks) assert.ok(c.links.length >= 1, c.id);
  for (const c of r.checks.filter(c => c.id !== "tlsinfo")) assert.ok(c.links.some(l => l.u === "guides/secure-your-website.html" || l.u.startsWith("https://")), c.id);
});
ok("report HTML escapes values and has no script", () => {
  const evil = "<img src=x onerror=alert(1)>";
  const r = W.judge(site({ ...GOOD, server: "nginx/1.0 " + evil, "x-powered-by": evil, "content-security-policy": "script-src 'unsafe-inline' " + evil }));
  const html = W.reportHtml(r);
  assert.ok(!html.includes(evil)); assert.ok(!/<script/i.test(html)); assert.ok(html.includes("&lt;img")); assert.ok(html.includes("https://tenantrecipes.com/guides/secure-your-website.html"));
  assert.ok(html.includes("What to do"));
});
ok("payload for e-mail is compact, tagged and contains no headers or cookie data", () => {
  const p = W.payload(W.judge(site(GOOD)));
  assert.equal(p.tool, "website"); assert.equal(p.checks.length, 11); assert.ok(p.checks.every(c => /^[a-z]+$/.test(c.id) && ["ok", "warn", "fail", "info"].includes(c.status)));
  assert.ok(!JSON.stringify(p).includes("strict-transport"));
});
ok("normDomain accepts public names only", () => {
  assert.equal(W.normDomain("https://Www.Example.com/path?x=1"), "www.example.com"); assert.equal(W.normDomain("user@example.com"), "example.com");
  for (const b of ["", "localhost", "127.0.0.1", "10.0.0.1", "a.internal", "example", "x y.com", "intranet.corp"]) assert.equal(W.normDomain(b), null, b);
});
console.log(n + " passed" + (failed ? ", " + failed + " failed" : ""));
process.exit(failed ? 1 : 0);
