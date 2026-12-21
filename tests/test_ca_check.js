// Tests for the Conditional Access policy JSON reviewer & baseline gap check.
const assert = require("node:assert/strict");
const fs = require("node:fs"), path = require("node:path");
const CA = require("../assets/ca-check.js");
const root = path.join(__dirname, ".."), dist = path.join(root, "dist");
let n = 0, failed = 0;
const ok = (name, fn) => { try { fn(); n++; console.log("ok  ", name); } catch (e) { failed++; console.log("FAIL", name, e.message.split("\n")[0]); } };

ok("parses Graph {value: [...]}, array, and single policy object; rejects invalid JSON", () => {
  assert.equal(CA.parsePolicies(CA.SAMPLE_POLICIES).length, 6);
  assert.equal(CA.parsePolicies(JSON.stringify(CA.SAMPLE_POLICIES.value)).length, 6);
  assert.equal(CA.parsePolicies(JSON.stringify(CA.SAMPLE_POLICIES.value[0])).length, 1);
  assert.throws(() => CA.parsePolicies(""), /Paste Conditional Access/);
  assert.throws(() => CA.parsePolicies("{bad json"), /Invalid JSON/);
  assert.throws(() => CA.parsePolicies("{}"), /No Conditional Access policies/);
});

ok("sample tenant catches missing break-glass exclusion, report-only deviceCodeFlow, missing phishing-resistant MFA, and MFA-OR-device operator", () => {
  const rep = CA.analyze(CA.SAMPLE_POLICIES, { breakGlassIds: "11111111-1111-1111-1111-111111111111" });
  assert.equal(rep.inventory.length, 6);
  const bg = rep.checks.find(c => c.title.includes("break-glass"));
  assert.equal(bg.status, "fail");
  assert.ok(bg.details.some(d => d.includes("CA003")));
  const leg = rep.checks.find(c => c.title === "Block legacy authentication");
  assert.equal(leg.status, "ok");
  const dcf = rep.checks.find(c => c.title === "Block device code authentication flow");
  assert.equal(dcf.status, "warn");
  const pr = rep.checks.find(c => c.title === "Phishing-resistant MFA for administrators");
  assert.equal(pr.status, "warn");
  const op = rep.checks.find(c => c.title.includes("Grant operators"));
  assert.equal(op.status, "warn");
});

ok("fully hardened baseline tenant scores 100 / A with 0 fails and 0 warns", () => {
  const bgId = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa";
  const hardened = [
    {
      displayName: "Block legacy auth", state: "enabled",
      conditions: { clientAppTypes: ["exchangeActiveSync", "other"], applications: { includeApplications: ["All"] }, users: { includeUsers: ["All"], excludeGroups: [bgId] } },
      grantControls: { operator: "OR", builtInControls: ["block"] }
    },
    {
      displayName: "Admins phishing-resistant MFA", state: "enabled",
      conditions: { clientAppTypes: ["all"], applications: { includeApplications: ["All"] }, users: { includeRoles: ["62e90394-69f5-4237-9190-012177145e10"], excludeGroups: [bgId] } },
      grantControls: { operator: "OR", authenticationStrength: { id: "00000000-0000-0000-0000-000000000004", displayName: "Phishing-resistant MFA" } },
      sessionControls: { signInFrequency: { value: 4, type: "hours", isEnabled: true } }
    },
    {
      displayName: "All users MFA", state: "enabled",
      conditions: { clientAppTypes: ["all"], applications: { includeApplications: ["All"] }, users: { includeUsers: ["All"], excludeGroups: [bgId] } },
      grantControls: { operator: "OR", builtInControls: ["mfa"] }
    },
    {
      displayName: "Block device code flow", state: "enabled",
      conditions: { clientAppTypes: ["all"], authenticationFlows: { transferMethods: "deviceCodeFlow" }, applications: { includeApplications: ["All"] }, users: { includeUsers: ["All"], excludeGroups: [bgId] } },
      grantControls: { operator: "OR", builtInControls: ["block"] }
    },
    {
      displayName: "Require compliant device", state: "enabled",
      conditions: { clientAppTypes: ["all"], applications: { includeApplications: ["Office365"] }, users: { includeUsers: ["All"], excludeGroups: [bgId] } },
      grantControls: { operator: "AND", builtInControls: ["compliantDevice"] }
    },
    {
      displayName: "High sign-in risk", state: "enabled",
      conditions: { clientAppTypes: ["all"], signInRiskLevels: ["high"], applications: { includeApplications: ["All"] }, users: { includeUsers: ["All"], excludeGroups: [bgId] } },
      grantControls: { operator: "OR", builtInControls: ["mfa"] }
    }
  ];
  const rep = CA.analyze(hardened, { breakGlassIds: bgId });
  assert.equal(rep.score, 100, "score=" + rep.score);
  assert.equal(rep.grade, "A");
  assert.equal(rep.counts.fail, 0);
  assert.equal(rep.counts.warn, 0);
});

ok("unconditional Block-All policy is flagged as a lockout hazard", () => {
  const rep = CA.analyze([{
    displayName: "Oops Block Everything", state: "enabled",
    conditions: { clientAppTypes: ["all"], applications: { includeApplications: ["All"] }, users: { includeUsers: ["All"], excludeGroups: ["bg"] } },
    grantControls: { operator: "OR", builtInControls: ["block"] }
  }]);
  const haz = rep.checks.find(c => c.title.includes("Block-All"));
  assert.equal(haz.status, "fail");
});

ok("reportHtml produces valid standalone HTML with policy inventory", () => {
  const rep = CA.analyze(CA.SAMPLE_POLICIES);
  const h = CA.reportHtml(rep);
  assert.ok(h.startsWith("<!doctype html>"));
  assert.ok(h.includes("Parsed policy inventory"));
  assert.ok(h.includes("CA001: Block legacy authentication"));
});

ok("every internal link target in checks exists in dist/ when built", () => {
  if (!fs.existsSync(dist)) { console.log("      (dist/ missing: link check skipped)"); return; }
  const rep = CA.analyze(CA.SAMPLE_POLICIES);
  for (const c of rep.checks) {
    for (const l of (c.links || [])) {
      if (/^https?:/.test(l.u)) continue;
      assert.ok(fs.existsSync(path.join(dist, l.u)), c.title + " -> " + l.u);
    }
  }
});

console.log(`\n${n} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
