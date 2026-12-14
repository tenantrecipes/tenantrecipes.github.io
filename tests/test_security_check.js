// Unit tests for assets/security-check.js with mocked DNS and Entra responses (no network).
const assert = require("node:assert/strict");
const SC = require("../assets/security-check.js");

function mockResolve(zone) {
  return async (name, type) => {
    const k = name.toLowerCase() + "|" + type;
    const v = zone[k];
    if (v === "NXDOMAIN") return { status: 3, ad: false, answers: [] };
    return { status: 0, ad: !!zone.__ad, answers: v || [] };
  };
}
const entra = found => async () => ({ json: async () => found ? { token_endpoint: "https://login.microsoftonline.com/11111111-2222-3333-4444-555555555555/oauth2/token", issuer: "https://sts.windows.net/11111111-2222-3333-4444-555555555555/", tenant_region_scope: "EU" } : { error: "invalid_tenant" } });
const by = (r, id) => r.checks.find(c => c.id === id);
let n = 0; const ok = (name, fn) => fn().then(() => { n++; console.log("ok  ", name); }, e => { console.log("FAIL", name, e.message); process.exitCode = 1; });

(async () => {
  await ok("domain normalisation", async () => {
    assert.equal(SC.normDomain(" HTTPS://WWW.Example.COM/path "), "www.example.com");
    assert.equal(SC.normDomain("user@contoso.com"), "contoso.com");
    for (const bad of ["", "localhost", "a.local", "127.0.0.1", "nodots", "-bad.com", "x.example"]) assert.equal(SC.normDomain(bad), null, bad);
  });
  await ok("well-configured M365 domain gets A", async () => {
    const z = { __ad: true, "good.com|MX": ["0 good-com.mail.protection.outlook.com."], "good.com|TXT": ['"v=spf1 include:spf.protection.outlook.com -all"'],
      "spf.protection.outlook.com|TXT": ['"v=spf1 ip4:1.2.3.0/24 -all"'], "_dmarc.good.com|TXT": ['"v=DMARC1; p=reject; rua=mailto:d@good.com"'],
      "selector1._domainkey.good.com|CNAME": ["selector1-good-com._domainkey.good.onmicrosoft.com."], "selector2._domainkey.good.com|CNAME": ["selector2-good-com._domainkey.good.onmicrosoft.com."],
      "_mta-sts.good.com|TXT": ['"v=STSv1; id=20260101"'], "_smtp._tls.good.com|TXT": ['"v=TLSRPTv1; rua=mailto:t@good.com"'], "good.com|CAA": ['0 issue "letsencrypt.org"'],
      "autodiscover.good.com|CNAME": ["autodiscover.outlook.com."], "enterpriseenrollment.good.com|CNAME": ["enterpriseenrollment-s.manage.microsoft.com."] };
    const r = await SC.run("good.com", mockResolve(z), entra(true));
    assert.equal(r.grade, "A"); assert.equal(r.score, 100);
    assert.equal(by(r, "dkim").status, "ok"); assert.equal(by(r, "autodiscover").status, "ok"); assert.equal(by(r, "enrollment").status, "ok");
    assert.equal(by(r, "entra").status, "ok"); assert.ok(by(r, "entra").records[0].includes("11111111"));
    assert.equal(r.checks.length, 17);
  });
  await ok("missing SPF/DMARC fail with fix text and guide links", async () => {
    const z = { "bad.com|MX": ["10 mx.bad.com."] };
    const r = await SC.run("bad.com", mockResolve(z), entra(false));
    assert.equal(by(r, "spf").status, "fail"); assert.ok(by(r, "spf").fix.length > 10);
    assert.equal(by(r, "dmarc").status, "fail"); assert.ok(by(r, "dmarc").links.length);
    assert.ok(["D", "F"].includes(r.grade), r.grade);
    assert.equal(by(r, "entra").status, "info");
  });
  await ok("DMARC p=none is a warning; SPF +all fails", async () => {
    const z = { "soft.com|MX": ["10 mx.soft.com."], "soft.com|TXT": ['"v=spf1 +all"'], "_dmarc.soft.com|TXT": ['"v=DMARC1; p=none"'] };
    const r = await SC.run("soft.com", mockResolve(z), entra(false));
    assert.equal(by(r, "dmarc").status, "warn"); assert.equal(by(r, "spf").status, "fail");
  });
  await ok("empty DKIM key (p=) is not counted as published", async () => {
    const z = { "parked.com|MX": ["0 ."], "parked.com|TXT": ['"v=spf1 -all"'], "selector1._domainkey.parked.com|TXT": ['"v=DKIM1; p="'], "selector2._domainkey.parked.com|TXT": ['"v=DKIM1; p="'] };
    const r = await SC.run("parked.com", mockResolve(z), entra(false));
    assert.notEqual(by(r, "dkim").status, "ok"); assert.equal(by(r, "mtasts").status, "info");
  });
  await ok("M365 mail domain without autodiscover gets a warning", async () => {
    const z = { "m.com|MX": ["0 m-com.mail.protection.outlook.com."] };
    const r = await SC.run("m.com", mockResolve(z), entra(true));
    assert.equal(by(r, "autodiscover").status, "warn"); assert.equal(by(r, "dkim").status, "fail");
  });
  await ok("NXDOMAIN reported", async () => {
    const r = await SC.run("nope-zz.com", mockResolve({ "nope-zz.com|MX": "NXDOMAIN" }), entra(false));
    assert.equal(r.nx, true);
  });
  await ok("informational M365 checks do not change the score", async () => {
    const base = { "s.com|MX": ["10 mx.s.com."], "s.com|TXT": ['"v=spf1 -all"'], "_dmarc.s.com|TXT": ['"v=DMARC1; p=reject"'] };
    const a = await SC.run("s.com", mockResolve(base), entra(false));
    const b = await SC.run("s.com", mockResolve({ ...base, "sip.s.com|CNAME": ["sipdir.online.lync.com."] }), entra(true));
    assert.equal(a.score, b.score);
  });
  console.log(n + " passed");
})();
