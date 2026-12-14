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
  const crypto = require("node:crypto");
  const spki = bits => crypto.generateKeyPairSync("rsa", { modulusLength: bits }).publicKey.export({ type: "spki", format: "der" }).toString("base64");
  const mxz = { "10 mx.t.com.": 1 };
  const base = (extra = {}) => ({ "t.com|MX": ["10 t-com.mail.protection.outlook.com."], "t.com|TXT": ['"v=spf1 include:spf.protection.outlook.com -all"'], "spf.protection.outlook.com|TXT": ['"v=spf1 -all"'], "_dmarc.t.com|TXT": ['"v=DMARC1; p=reject"'],
    "_mta-sts.t.com|TXT": ['"v=STSv1; id=1"'], ...extra });
  await ok("mx pattern matching follows RFC 8461 (wildcard = exactly one label)", async () => {
    assert.equal(SC.mxMatches("*.mail.protection.outlook.com", "t-com.mail.protection.outlook.com"), true);
    assert.equal(SC.mxMatches("*.example.com", "a.b.example.com"), false);
    assert.equal(SC.mxMatches("*.example.com", "example.com"), false);
    assert.equal(SC.mxMatches("mail.example.com", "MAIL.example.com."), true);
    assert.equal(SC.mxMatches("mail.example.com", "mail.example.com.evil.net"), false);
    assert.equal(SC.mxMatches("*.example.com", "x.notexample.com"), false);
  });
  const pol = (mode, mx, extra = {}) => async () => ({ found: true, status: 200, contentType: "text/plain", policy: { version: "STSv1", mode, mx, maxAge: 604800, errors: [] }, ...extra });
  await ok("MTA-STS policy: enforce + matching mx = ok", async () => {
    const r = await SC.run("t.com", mockResolve(base()), entra(false), { policyLookup: pol("enforce", ["*.mail.protection.outlook.com"]) });
    assert.equal(by(r, "mtasts").status, "ok"); assert.equal(by(r, "mtasts").score, 1);
  });
  await ok("MTA-STS policy: enforce but mx mismatch = fail; testing = warn; none = warn", async () => {
    assert.equal(by(await SC.run("t.com", mockResolve(base()), entra(false), { policyLookup: pol("enforce", ["mail.other.com"]) }), "mtasts").status, "fail");
    assert.equal(by(await SC.run("t.com", mockResolve(base()), entra(false), { policyLookup: pol("testing", ["*.mail.protection.outlook.com"]) }), "mtasts").status, "warn");
    assert.equal(by(await SC.run("t.com", mockResolve(base()), entra(false), { policyLookup: pol("none", ["*.mail.protection.outlook.com"]) }), "mtasts").status, "warn");
  });
  await ok("MTA-STS policy: missing/invalid file and lookup failure are handled", async () => {
    const miss = await SC.run("t.com", mockResolve(base()), entra(false), { policyLookup: async () => ({ found: false, error: "bad-status", status: 404 }) });
    assert.equal(by(miss, "mtasts").status, "warn"); assert.ok(by(miss, "mtasts").fix.includes("mta-sts.t.com"));
    const inv = await SC.run("t.com", mockResolve(base()), entra(false), { policyLookup: async () => ({ found: true, contentType: "text/plain", policy: { mode: "enforce", mx: [], maxAge: 1, errors: ["no mx lines"] } }) });
    assert.equal(by(inv, "mtasts").status, "fail");
    const down = await SC.run("t.com", mockResolve(base()), entra(false), { policyLookup: async () => { throw new Error("net"); } });
    assert.equal(by(down, "mtasts").status, "ok"); assert.ok(by(down, "mtasts").details.join(" ").includes("not checked"));
    const none = await SC.run("t.com", mockResolve(base()), entra(false), {});
    assert.equal(by(none, "mtasts").status, "ok");
  });
  await ok("RSA modulus size is read from the DKIM key", async () => {
    assert.equal(SC.rsaModulusBits(spki(1024)), 1024); assert.equal(SC.rsaModulusBits(spki(2048)), 2048); assert.equal(SC.rsaModulusBits("AAAA"), null);
  });
  await ok("selector list is normalised and limited", async () => {
    assert.deepEqual(SC.normSelectors("Google, k1;selector-2  s1.sub, google"), ["google", "k1", "selector-2", "s1.sub"]);
    assert.deepEqual(SC.normSelectors("sel!, -x, a/b, _x, ok"), ["ok"]);
    assert.equal(SC.normSelectors("a,b,c,d,e,f,g").length, 5); assert.deepEqual(SC.normSelectors(""), []);
  });
  await ok("custom DKIM selectors: 2048 ok, 1024 warn, revoked fail, missing fail, t=y warn", async () => {
    const z = base({ "good._domainkey.t.com|TXT": ['"v=DKIM1; k=rsa; p=' + spki(2048) + '"'], "old._domainkey.t.com|TXT": ['"v=DKIM1; p=' + spki(1024) + '"'], "rev._domainkey.t.com|TXT": ['"v=DKIM1; p="'], "test._domainkey.t.com|TXT": ['"v=DKIM1; t=y; p=' + spki(2048) + '"'] });
    const st = async sel => by(await SC.run("t.com", mockResolve(z), entra(false), { selectors: sel }), "dkimcustom");
    assert.equal((await st("good")).status, "ok"); assert.equal((await st("old")).status, "warn"); assert.equal((await st("rev")).status, "fail");
    assert.equal((await st("missing")).status, "fail"); assert.equal((await st("test")).status, "warn"); assert.equal((await st("good, old")).status, "warn");
    assert.equal(by(await SC.run("t.com", mockResolve(z), entra(false), {}), "dkimcustom"), undefined);
  });
  await ok("a valid custom selector lifts the non-Microsoft DKIM check", async () => {
    const z = { "o.com|MX": ["10 mx.o.com."], "o.com|TXT": ['"v=spf1 -all"'], "_dmarc.o.com|TXT": ['"v=DMARC1; p=reject"'], "k1._domainkey.o.com|TXT": ['"v=DKIM1; p=' + spki(2048) + '"'] };
    const r = await SC.run("o.com", mockResolve(z), entra(false), { selectors: "k1" });
    assert.equal(by(r, "dkim").status, "ok"); assert.equal(by(r, "dkimcustom").status, "ok");
  });
  await ok("every check links to a guide, recipe or source", async () => {
    const r = await SC.run("t.com", mockResolve(base({ "t.com|CAA": ['0 issue "x.org"'] })), entra(true), {});
    for (const c of r.checks) assert.ok(c.links.length >= 1, c.id);
    const guides = id => by(r, id).links.some(l => /^guides\//.test(l.u));
    for (const id of ["mx", "spf", "dmarc", "dkim", "mtasts", "tlsrpt", "bimi", "caa", "dnssec", "autodiscover", "enrollment", "registration", "entra"]) assert.ok(guides(id), id + " has a guide link");
  });
  console.log(n + " passed");
})();
