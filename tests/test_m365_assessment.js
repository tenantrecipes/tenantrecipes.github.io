// Tests for the Microsoft 365 security self-assessment: data integrity (needs a built dist/ for the link checks), scoring, ordering and report HTML.
const assert = require("node:assert/strict");
const fs = require("node:fs"), path = require("node:path");
const A = require("../assets/m365-assessment.js");
const data = require("../data/self_assessment.json");
const root = path.join(__dirname, ".."), dist = path.join(root, "dist");
let n = 0, failed = 0;
const ok = (name, fn) => { try { fn(); n++; console.log("ok  ", name); } catch (e) { failed++; console.log("FAIL", name, e.message.split("\n")[0]); } };
const all = v => Object.fromEntries(data.questions.map(q => [q.id, v]));

ok("25 to 35 questions in five areas, unique ids, valid weights and areas", () => {
  assert.ok(data.questions.length >= 25 && data.questions.length <= 35, String(data.questions.length));
  assert.deepEqual(data.areas.map(a => a.id), ["identity", "devices", "email", "data", "logging"]);
  assert.equal(new Set(data.questions.map(q => q.id)).size, data.questions.length);
  for (const q of data.questions) {
    assert.ok([1, 2, 3].includes(q.w), q.id); assert.ok(data.areas.some(a => a.id === q.area), q.id);
    for (const k of ["q", "why", "fix", "how"]) assert.ok(typeof q[k] === "string" && q[k].length > 20, q.id + "." + k);
    assert.ok(q.q.endsWith("?") || q.q.endsWith("."), q.id);
  }
  for (const a of data.areas) assert.ok(data.questions.filter(q => q.area === a.id).length >= 5, a.id);
});
ok("every question maps to at least one guide on the site, and every link target exists in dist", () => {
  if (!fs.existsSync(dist)) { console.log("      (dist/ missing: link existence skipped, run build.py first)"); return; }
  for (const q of data.questions) {
    assert.ok(q.links.some(l => /^guides\//.test(l.u)), q.id + " has no site guide");
    for (const l of q.links) { if (/^https:\/\//.test(l.u)) continue; assert.ok(fs.existsSync(path.join(dist, l.u)), q.id + " -> " + l.u); }
  }
});
ok("the guides of 2026-12-14 are all used by at least one question", () => {
  const used = new Set(data.questions.flatMap(q => q.links.map(l => l.u)));
  for (const s of ["entra-pim-admin-roles-just-in-time", "defender-office-365-preset-policies-safe-links-attachments", "entra-app-consent-governance", "microsoft-365-audit-log-incident-ready", "intune-windows-compliance-require-compliant-device",
    "windows-laps-intune", "conditional-access-baseline-report-only-to-enforced", "m365-email-authentication-spf-dkim-dmarc", "entra-phishing-resistant-mfa-passkeys", "exchange-online-mta-sts-tls-rpt-bimi", "dnssec-caa-microsoft-365-domains", "entra-connect-sync-hardening", "entra-guest-access-cross-tenant-settings"])
    assert.ok(used.has("guides/" + s + ".html"), s);
});
ok("all Yes = 100 / A; all No = 0 / F; nothing answered = 0 and reported as unanswered", () => {
  let r = A.assess(data, all("yes")); assert.equal(r.score, 100); assert.equal(r.grade, "A"); assert.equal(r.actions.length, 0); assert.ok(r.areas.every(a => a.score === 100));
  r = A.assess(data, all("no")); assert.equal(r.score, 0); assert.equal(r.grade, "F"); assert.equal(r.actions.length, data.questions.length); assert.equal(r.counts.no, data.questions.length);
  r = A.assess(data, {}); assert.equal(r.score, 0); assert.equal(r.answered, 0); assert.ok(r.actions.every(a => a.unanswered && a.status === "unknown"));
  r = A.assess(data, all("unknown")); assert.equal(r.score, 0); assert.equal(r.counts.unknown, data.questions.length);
});
ok("scoring is weighted, per area and overall, and ignores invalid answers", () => {
  const ids = data.questions.filter(q => q.area === "identity");
  const ans = {}; ids.filter(q => q.w === 3).forEach(q => { ans[q.id] = "yes"; });
  const r = A.assess(data, { ...ans, [ids[ids.length - 1].id]: "maybe" });
  const idArea = r.areas.find(a => a.id === "identity"), max = ids.reduce((s, q) => s + q.w, 0), earned = ids.filter(q => q.w === 3).reduce((s, q) => s + q.w, 0);
  assert.equal(idArea.score, Math.round(100 * earned / max)); assert.equal(idArea.max, max);
  assert.equal(r.areas.find(a => a.id === "devices").score, 0);
  const tmax = data.questions.reduce((s, q) => s + q.w, 0); assert.equal(r.score, Math.round(100 * earned / tmax));
  assert.equal(A.assess(data, { [data.questions[0].id]: "yes" }).answered, 1);
});
ok("grade boundaries follow A 90, B 75, C 60, D 40", () => {
  const withScore = target => { let best = null; const qs = data.questions.slice(); const ans = {}; let earned = 0; const total = qs.reduce((s, q) => s + q.w, 0);
    for (const q of qs) { if (Math.round(100 * (earned + q.w) / total) <= target) { ans[q.id] = "yes"; earned += q.w; } } return A.assess(data, ans); };
  for (const [t, g] of [[95, "A"], [80, "B"], [65, "C"], [45, "D"], [20, "F"]]) { const r = withScore(t); assert.ok(r.score <= t && r.score > t - 12, t + ":" + r.score); assert.equal(r.grade, g, t + ":" + r.score); }
});
ok("actions are ordered by weight, then No before Not sure, then area; Yes answers never appear", () => {
  const ans = {}; data.questions.forEach((q, i) => { ans[q.id] = i % 3 === 0 ? "yes" : i % 3 === 1 ? "no" : "unknown"; });
  const r = A.assess(data, ans);
  assert.ok(r.actions.every(a => ans[a.id] !== "yes")); assert.equal(r.actions.length, data.questions.filter(q => ans[q.id] !== "yes").length);
  for (let i = 1; i < r.actions.length; i++) {
    const a = r.actions[i - 1], b = r.actions[i];
    assert.ok(a.w >= b.w, "weight order"); if (a.w === b.w) assert.ok((a.status === "no" ? 0 : 1) <= (b.status === "no" ? 0 : 1), "No before Not sure");
  }
  assert.equal(r.actions[0].w, 3);
});
ok("a Not sure answer tells the reader where to find out first; a No goes straight to the fix", () => {
  const q = data.questions[0];
  const u = A.assess(data, { [q.id]: "unknown" }).actions.find(a => a.id === q.id), no = A.assess(data, { [q.id]: "no" }).actions.find(a => a.id === q.id);
  assert.ok(A.actionLine(u).startsWith("Find out first: " + q.how)); assert.equal(A.actionLine(no), q.fix);
});
ok("report HTML is standalone, escaped and carries absolute guide links, the weights note and no script", () => {
  const evil = { ...data, questions: data.questions.map((q, i) => i === 0 ? { ...q, q: "<img src=x onerror=alert(1)> ok?" } : q) };
  const html = A.reportHtml(A.assess(evil, all("no")), evil, new Date("2026-12-14T08:00:00Z"));
  assert.ok(html.startsWith("<!doctype html>")); assert.ok(!html.includes("<img src=x")); assert.ok(!/<script/i.test(html)); assert.ok(html.includes("&lt;img"));
  assert.ok(html.includes("https://tenantrecipes.com/guides/entra-pim-admin-roles-just-in-time.html")); assert.ok(html.includes("own weighting")); assert.ok(html.includes("Do first (high impact)"));
});
ok("the page logic makes no network calls and keeps no storage", () => {
  for (const f of ["m365-assessment.js"]) {
    const src = fs.readFileSync(path.join(root, "assets", f), "utf8");
    for (const bad of ["fetch(", "XMLHttpRequest", "sendBeacon", "WebSocket", "localStorage", "sessionStorage", "indexedDB", "document.cookie", "EventSource"]) assert.ok(!src.includes(bad), f + " uses " + bad);
  }
});
ok("built page: embeds the same data, shows the weights, loads no network-capable config and has no e-mail form", () => {
  const f = path.join(dist, "tools", "m365-self-assessment", "index.html");
  if (!fs.existsSync(f)) { console.log("      (page not built: skipped)"); return; }
  const html = fs.readFileSync(f, "utf8");
  const m = /<script type="application\/json" id="sa-data">(.*?)<\/script>/s.exec(html); assert.ok(m, "data block");
  assert.deepEqual(JSON.parse(m[1]), data);
  assert.equal((html.match(/<fieldset class="sa-area">/g) || []).length, 5); assert.equal((html.match(/type="radio"/g) || []).length, data.questions.length * 3);
  assert.ok(html.includes("our weighting")); assert.ok(html.includes('class="sa-w"')); assert.ok(!html.includes("sc-mail-form")); assert.ok(/<script src="[^"]*m365-assessment\.js[^"]*" data-rel="[^"]*" defer>/.test(html), "assessment script tag has no endpoint/sitekey attributes");
  const csp = /Content-Security-Policy" content="([^"]*)"/.exec(html)[1]; assert.ok(/connect-src 'self'( https:\/\/[a-z.]*goatcounter\.com)?( https:\/\/[a-z.-]+workers\.dev)?;/.test(csp), csp);
});
console.log(n + " passed" + (failed ? ", " + failed + " failed" : ""));
process.exit(failed ? 1 : 0);
