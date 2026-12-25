/* Tenant Recipes: Conditional Access policy JSON reviewer & baseline gap check (2026-12-21).
   Runs 100% in the browser: no network requests, no storage. Uses assets/report-ui.js (TRReport) for graded output and HTML export.
   Supports: single Graph conditionalAccessPolicy object, JSON array of policies, or Graph API { "value": [...] } response. */
(function (root) {
  "use strict";
  var R = (typeof module !== "undefined" && module.exports) ? require("./report-ui.js") : root.TRReport;

  var GROUPS = [
    ["safety", "Lockout safety & break-glass guardrails"],
    ["baseline", "Microsoft Entra baseline coverage"],
    ["hardening", "Device compliance, risk & session hygiene"]
  ];

  /* Microsoft Entra built-in privileged directory role template IDs (Microsoft Learn: Entra built-in roles). */
  var ADMIN_ROLES = {
    "62e90394-69f5-4237-9190-012177145e10": "Global Administrator",
    "e8611ab8-c189-46e8-94e1-60213ab1f814": "Privileged Role Administrator",
    "194ae4cb-b126-40b2-bd5b-6091b380977d": "Security Administrator",
    "b1be1c3e-b65d-4f19-8427-f6fa0d97feb9": "Conditional Access Administrator",
    "3a2c62db-5318-420d-8d74-23affee5d9d5": "Intune Administrator",
    "29232cdf-9323-42fd-ade2-1d097af3e4de": "Exchange Administrator",
    "f28a1f50-f6e7-4571-818b-6a12f2af6b6c": "SharePoint Administrator",
    "fe930be7-5e62-47db-91af-98c3a49a38b1": "User Administrator",
    "9b895d92-2cd3-44c7-9d02-a6ac2d5ea5c3": "Application Administrator",
    "158c047a-c907-4556-b7ef-446551a6b5f7": "Cloud Application Administrator",
    "c4e39bd9-1100-46d3-8c65-fb160da0071f": "Authentication Administrator",
    "7be44c8a-adaf-4e2a-84d6-ab2649e08a13": "Privileged Authentication Administrator",
    "729827e3-9c14-49f7-bb1b-9608f156bbb8": "Helpdesk Administrator",
    "b0f54661-2d74-4c50-afa3-1ec803f12efe": "Billing Administrator"
  };

  /* Built-in Entra authentication strength policy IDs (Microsoft Graph v1.0). */
  var PHISHING_RESISTANT_STRENGTH_ID = "00000000-0000-0000-0000-000000000004";

  var SAMPLE_POLICIES = {
    value: [
      {
        displayName: "CA001: Block legacy authentication",
        state: "enabled",
        conditions: {
          clientAppTypes: ["exchangeActiveSync", "other"],
          applications: { includeApplications: ["All"], excludeApplications: [] },
          users: { includeUsers: ["All"], excludeUsers: [], excludeGroups: ["11111111-1111-1111-1111-111111111111"] }
        },
        grantControls: { operator: "OR", builtInControls: ["block"] },
        sessionControls: null
      },
      {
        displayName: "CA002: Require MFA for admins",
        state: "enabled",
        conditions: {
          clientAppTypes: ["all"],
          applications: { includeApplications: ["All"], excludeApplications: [] },
          users: {
            includeUsers: [],
            includeRoles: [
              "62e90394-69f5-4237-9190-012177145e10",
              "e8611ab8-c189-46e8-94e1-60213ab1f814",
              "194ae4cb-b126-40b2-bd5b-6091b380977d",
              "b1be1c3e-b65d-4f19-8427-f6fa0d97feb9",
              "3a2c62db-5318-420d-8d74-23affee5d9d5"
            ],
            excludeUsers: [],
            excludeGroups: ["11111111-1111-1111-1111-111111111111"]
          }
        },
        grantControls: { operator: "OR", builtInControls: ["mfa"] },
        sessionControls: {
          signInFrequency: { value: 4, type: "hours", isEnabled: true },
          persistentBrowser: { mode: "never", isEnabled: true }
        }
      },
      {
        displayName: "CA003: Require MFA for all users",
        state: "enabled",
        conditions: {
          clientAppTypes: ["all"],
          applications: { includeApplications: ["All"], excludeApplications: [] },
          users: { includeUsers: ["All"], excludeUsers: [], excludeGroups: [] }
        },
        grantControls: { operator: "OR", builtInControls: ["mfa"] },
        sessionControls: null
      },
      {
        displayName: "CA004: Block device code flow",
        state: "enabledForReportingButNotEnforced",
        conditions: {
          clientAppTypes: ["all"],
          authenticationFlows: { transferMethods: "deviceCodeFlow" },
          applications: { includeApplications: ["All"], excludeApplications: [] },
          users: { includeUsers: ["All"], excludeUsers: [], excludeGroups: ["11111111-1111-1111-1111-111111111111"] }
        },
        grantControls: { operator: "OR", builtInControls: ["block"] },
        sessionControls: null
      },
      {
        displayName: "CA005: Require compliant device for M365",
        state: "enabled",
        conditions: {
          clientAppTypes: ["browser", "mobileAppsAndDesktopClients"],
          applications: { includeApplications: ["Office365"], excludeApplications: [] },
          users: { includeUsers: ["All"], excludeUsers: [], excludeGroups: ["11111111-1111-1111-1111-111111111111"] }
        },
        grantControls: { operator: "OR", builtInControls: ["compliantDevice", "mfa"] },
        sessionControls: null
      },
      {
        displayName: "CA006: Legacy pilot (disabled)",
        state: "disabled",
        conditions: {
          clientAppTypes: ["all"],
          applications: { includeApplications: ["All"], excludeApplications: [] },
          users: { includeUsers: ["All"], excludeUsers: [], excludeGroups: [] }
        },
        grantControls: { operator: "OR", builtInControls: ["mfa"] },
        sessionControls: null
      }
    ]
  };

  function arr(v) { return Array.isArray(v) ? v : []; }
  function lcArr(v) { return arr(v).map(function (x) { return String(x || "").toLowerCase(); }); }
  function stateOf(p) { return String((p && p.state) || "").toLowerCase(); }
  function isEnabled(p) { return stateOf(p) === "enabled"; }
  function isReportOnly(p) { return stateOf(p) === "enabledforreportingbutnotenforced"; }
  function nameOf(p, i) { return (p && p.displayName && String(p.displayName).trim()) || ("Policy #" + (i + 1)); }

  function parsePolicies(raw) {
    var obj;
    if (typeof raw === "string") {
      var trimmed = raw.trim();
      if (!trimmed) throw new Error("Paste Conditional Access policy JSON or load the sample first.");
      try { obj = JSON.parse(trimmed); } catch (e) { throw new Error("Invalid JSON: " + e.message); }
    } else {
      obj = raw;
    }
    var list = null;
    if (Array.isArray(obj)) list = obj;
    else if (obj && Array.isArray(obj.value)) list = obj.value;
    else if (obj && Array.isArray(obj.policies)) list = obj.policies;
    else if (obj && typeof obj === "object" && (obj.conditions || obj.grantControls || obj.state || obj.displayName)) list = [obj];
    if (!list || !list.length) throw new Error("No Conditional Access policies found. Expected a policy object, an array of policies, or a Graph { 'value': [...] } export.");
    var valid = list.filter(function (p) { return p && typeof p === "object" && (p.conditions || p.grantControls || p.state || p.displayName); });
    if (!valid.length) throw new Error("The JSON parsed, but none of the entries look like Microsoft Entra Conditional Access policies (missing conditions/grantControls/state/displayName).");
    return valid;
  }

  function hasAllUsers(p) {
    var u = (p.conditions && p.conditions.users) || {};
    return lcArr(u.includeUsers).indexOf("all") >= 0;
  }

  function targetsAdminRoles(p) {
    var u = (p.conditions && p.conditions.users) || {};
    var roles = lcArr(u.includeRoles);
    return roles.some(function (r) { return Boolean(ADMIN_ROLES[r]); });
  }

  function hasAllApps(p) {
    var a = (p.conditions && p.conditions.applications) || {};
    return lcArr(a.includeApplications).indexOf("all") >= 0;
  }

  function hasAllOrO365Apps(p) {
    var a = (p.conditions && p.conditions.applications) || {};
    var inc = lcArr(a.includeApplications);
    return inc.indexOf("all") >= 0 || inc.indexOf("office365") >= 0;
  }

  function getExclusions(p) {
    var u = (p.conditions && p.conditions.users) || {};
    return {
      users: arr(u.excludeUsers).map(String),
      groups: arr(u.excludeGroups).map(String),
      roles: arr(u.excludeRoles).map(String)
    };
  }

  function controlsOf(p) {
    var g = p.grantControls || {};
    return lcArr(g.builtInControls);
  }

  function isBlock(p) { return controlsOf(p).indexOf("block") >= 0; }

  function requiresMfa(p) {
    var g = p.grantControls || {};
    var c = controlsOf(p);
    return c.indexOf("mfa") >= 0 || Boolean(g.authenticationStrength && (g.authenticationStrength.id || g.authenticationStrength.displayName));
  }

  function requiresPhishingResistantMfa(p) {
    var g = p.grantControls || {};
    var as = g.authenticationStrength;
    if (!as || typeof as !== "object") return false;
    var id = String(as.id || "").toLowerCase();
    var dn = String(as.displayName || "").toLowerCase();
    if (id === PHISHING_RESISTANT_STRENGTH_ID) return true;
    if (dn.indexOf("phishing-resistant") >= 0 || dn.indexOf("phishing resistant") >= 0) return true;
    var combos = lcArr(as.allowedCombinations);
    if (combos.length && combos.every(function (x) { return x === "fido2" || x === "windowshelloforbusiness" || x === "x509certificatemultifactor"; })) return true;
    return false;
  }

  function hasDeviceCodeFlow(p) {
    var af = p.conditions && p.conditions.authenticationFlows;
    if (!af || !af.transferMethods) return false;
    return String(af.transferMethods).toLowerCase().indexOf("devicecodeflow") >= 0;
  }

  function isLegacyAuthBlock(p) {
    if (!isBlock(p)) return false;
    var apps = lcArr(p.conditions && p.conditions.clientAppTypes);
    return apps.indexOf("exchangeactivesync") >= 0 && apps.indexOf("other") >= 0;
  }

  function hasNarrowingConditions(p) {
    var c = p.conditions || {};
    var clientApps = lcArr(c.clientAppTypes);
    if (clientApps.length && clientApps.indexOf("all") < 0) return true;
    if (hasDeviceCodeFlow(p)) return true;
    if (c.locations && (arr(c.locations.includeLocations).length || arr(c.locations.excludeLocations).length)) return true;
    if (c.platforms && (arr(c.platforms.includePlatforms).length || arr(c.platforms.excludePlatforms).length)) return true;
    if (arr(c.signInRiskLevels).length || arr(c.userRiskLevels).length || arr(c.servicePrincipalRiskLevels).length) return true;
    if (c.devices && c.devices.deviceFilter && c.devices.deviceFilter.rule) return true;
    return false;
  }

  function parseKnownIds(str) {
    return String(str || "").split(/[s,;]+/).map(function (s) { return s.trim().toLowerCase(); }).filter(Boolean);
  }

  function summarizePolicy(p, i) {
    var u = (p.conditions && p.conditions.users) || {};
    var a = (p.conditions && p.conditions.applications) || {};
    var g = p.grantControls || {};
    var ex = getExclusions(p);
    var scope = [];
    if (hasAllUsers(p)) scope.push("All users");
    else if (arr(u.includeRoles).length) scope.push(arr(u.includeRoles).length + " role(s)");
    else if (arr(u.includeGroups).length) scope.push(arr(u.includeGroups).length + " group(s)");
    else if (arr(u.includeUsers).length) scope.push(arr(u.includeUsers).length + " user(s)");
    else scope.push("Scoped");

    if (hasAllApps(p)) scope.push("All apps");
    else if (lcArr(a.includeApplications).indexOf("office365") >= 0) scope.push("Office 365");
    else if (arr(a.includeApplications).length) scope.push(arr(a.includeApplications).length + " app(s)");
    else if (arr(a.includeUserActions).length) scope.push(arr(a.includeUserActions).join(", "));

    var ctrl = arr(g.builtInControls).slice();
    if (g.authenticationStrength) ctrl.push("authStrength:" + (g.authenticationStrength.displayName || g.authenticationStrength.id || "custom"));
    if (p.sessionControls && typeof p.sessionControls === "object") {
      Object.keys(p.sessionControls).forEach(function (k) {
        var v = p.sessionControls[k];
        if (v && (v.isEnabled === true || v.mode)) ctrl.push("session:" + k);
      });
    }
    return {
      name: nameOf(p, i),
      state: p.state || "unknown",
      scope: scope.join(" · "),
      exclusions: ex.users.length + ex.groups.length,
      controls: ctrl.length ? ctrl.join(", ") : "None"
    };
  }

  function analyze(raw, opts) {
    opts = opts || {};
    var policies = parsePolicies(raw);
    var knownIds = parseKnownIds(opts.breakGlassIds);
    var checks = [];
    var enabled = policies.filter(isEnabled);
    var reportOnly = policies.filter(isReportOnly);
    var disabled = policies.filter(function (p) { return stateOf(p) === "disabled"; });

    /* 1. Break-glass / emergency access exclusions (weight 20) */
    var broadEnabled = enabled.filter(function (p) { return hasAllUsers(p) || targetsAdminRoles(p); });
    var missingExcl = [];
    broadEnabled.forEach(function (p, idx) {
      var ex = getExclusions(p);
      var allEx = ex.users.concat(ex.groups).map(function (x) { return x.toLowerCase(); });
      if (knownIds.length) {
        var matched = knownIds.some(function (id) { return allEx.indexOf(id) >= 0; });
        if (!matched) missingExcl.push(nameOf(p, idx));
      } else if (allEx.length === 0) {
        missingExcl.push(nameOf(p, idx));
      }
    });
    if (!broadEnabled.length) {
      checks.push({
        group: "safety", weight: 20, score: 1, status: "info",
        title: "Emergency access (break-glass) exclusions",
        summary: "No enabled policies targeting All users or admin roles were found in this export.",
        fix: "Before enabling any broad policy, exclude your cloud-only emergency access group.",
        links: [{ t: "Recipe: Keep break-glass accounts out of CA", u: "recipes/ca-break-glass.html" }]
      });
    } else if (missingExcl.length === 0) {
      checks.push({
        group: "safety", weight: 20, score: 1, status: "ok",
        title: "Emergency access (break-glass) exclusions",
        summary: knownIds.length
          ? "All " + broadEnabled.length + " enabled broad/admin policies exclude at least one of your specified break-glass IDs."
          : "All " + broadEnabled.length + " enabled broad/admin policies have at least one user or group exclusion. Confirm those IDs match your emergency access group.",
        links: [
          { t: "Recipe: Keep break-glass accounts out of CA", u: "recipes/ca-break-glass.html" },
          { t: "Microsoft Learn: Emergency access accounts", u: "https://learn.microsoft.com/en-us/entra/identity/role-based-access-control/security-emergency-access" }
        ]
      });
    } else {
      checks.push({
        group: "safety", weight: 20, score: 0, status: "fail",
        title: "Emergency access (break-glass) exclusions missing",
        summary: missingExcl.length + " of " + broadEnabled.length + " enabled broad/admin policies lack " + (knownIds.length ? "your specified break-glass ID(s)." : "any user or group exclusion."),
        details: missingExcl.map(function (n) { return "Missing exclusion: " + n; }),
        fix: "Exclude your dedicated cloud-only emergency access group from every enabled policy targeting All users or administrator roles to prevent tenant lockout.",
        links: [
          { t: "Recipe: Keep break-glass accounts out of CA", u: "recipes/ca-break-glass.html" },
          { t: "Recipe: Avoid CA production lockout mistakes", u: "recipes/ca-production-lockout-mistakes.html" }
        ]
      });
    }

    /* 2. Broad block-all lockout hazard (weight 15) */
    var blockHazards = [];
    enabled.forEach(function (p, idx) {
      if (isBlock(p) && hasAllUsers(p) && hasAllApps(p) && !hasNarrowingConditions(p)) {
        blockHazards.push(nameOf(p, idx));
      }
    });
    checks.push({
      group: "safety", weight: 15, score: blockHazards.length ? 0 : 1,
      status: blockHazards.length ? "fail" : "ok",
      title: "No unconditional Block-All lockout policy",
      summary: blockHazards.length
        ? blockHazards.length + " enabled policy blocks All users and All apps without narrowing conditions (client apps, locations, platforms, risk or device filter)."
        : "No enabled policy unconditionally blocks All users on All cloud apps.",
      details: blockHazards.map(function (n) { return "High lockout risk: " + n; }),
      fix: "Scope Block policies with explicit conditions (e.g. legacy client apps, deviceCodeFlow, or untrusted locations) and always test in Report-only mode first.",
      links: [
        { t: "Recipe: Avoid CA production lockout mistakes", u: "recipes/ca-production-lockout-mistakes.html" },
        { t: "Recipe: Test CA in report-only first", u: "recipes/ca-report-only-first.html" }
      ]
    });

    /* 3. Rollout state hygiene (weight 5) */
    var stateStatus = enabled.length > 0 ? "ok" : "warn";
    checks.push({
      group: "safety", weight: 5, score: enabled.length > 0 ? 1 : 0.4, status: stateStatus,
      title: "Policy state distribution",
      summary: policies.length + " policies parsed: " + enabled.length + " enabled, " + reportOnly.length + " report-only, " + disabled.length + " disabled.",
      details: reportOnly.length ? ["Report-only policies do not enforce controls until switched to On: " + reportOnly.map(nameOf).join(", ")] : [],
      fix: "Review sign-in logs for report-only policies, then move validated baseline policies to On.",
      links: [{ t: "Recipe: Test CA in report-only first", u: "recipes/ca-report-only-first.html" }]
    });

    /* 4. Block legacy authentication (weight 15) */
    var legOn = enabled.filter(isLegacyAuthBlock);
    var legRo = reportOnly.filter(isLegacyAuthBlock);
    checks.push({
      group: "baseline", weight: 15,
      score: legOn.length ? 1 : (legRo.length ? 0.5 : 0),
      status: legOn.length ? "ok" : (legRo.length ? "warn" : "fail"),
      title: "Block legacy authentication",
      summary: legOn.length
        ? "Covered by enabled policy: " + legOn.map(nameOf).join(", ") + "."
        : (legRo.length ? "Only in report-only mode: " + legRo.map(nameOf).join(", ") + "." : "No enabled policy blocks both Exchange ActiveSync and Other legacy clients."),
      fix: "Enable a policy targeting All users and All cloud apps for clientAppTypes exchangeActiveSync + other with Grant = Block (excluding break-glass).",
      links: [
        { t: "Recipe: Block legacy authentication", u: "recipes/ca-block-legacy-auth.html" },
        { t: "Guide: Conditional Access baseline", u: "guides/conditional-access-baseline-report-only-to-enforced.html" }
      ]
    });

    /* 5. Require MFA for administrators (weight 12) */
    var adminMfaOn = enabled.filter(function (p) { return (targetsAdminRoles(p) || hasAllUsers(p)) && hasAllOrO365Apps(p) && requiresMfa(p); });
    var adminMfaRo = reportOnly.filter(function (p) { return (targetsAdminRoles(p) || hasAllUsers(p)) && hasAllOrO365Apps(p) && requiresMfa(p); });
    checks.push({
      group: "baseline", weight: 12,
      score: adminMfaOn.length ? 1 : (adminMfaRo.length ? 0.5 : 0),
      status: adminMfaOn.length ? "ok" : (adminMfaRo.length ? "warn" : "fail"),
      title: "Require MFA for administrators",
      summary: adminMfaOn.length
        ? "Covered by enabled policy: " + adminMfaOn.map(nameOf).join(", ") + "."
        : (adminMfaRo.length ? "Only in report-only mode: " + adminMfaRo.map(nameOf).join(", ") + "." : "No enabled policy requires MFA for privileged Entra directory roles."),
      fix: "Enforce MFA on all 14+ Microsoft-recommended privileged Entra roles (Global Admin, Privileged Role Admin, Security Admin, Intune Admin, etc.).",
      links: [
        { t: "Guide: Conditional Access baseline", u: "guides/conditional-access-baseline-report-only-to-enforced.html" },
        { t: "Guide: Entra PIM for admin roles", u: "guides/entra-pim-admin-roles-just-in-time.html" }
      ]
    });

    /* 6. Phishing-resistant MFA for administrators (weight 10) */
    var phishResOn = enabled.filter(function (p) { return (targetsAdminRoles(p) || hasAllUsers(p)) && requiresPhishingResistantMfa(p); });
    var phishResRo = reportOnly.filter(function (p) { return (targetsAdminRoles(p) || hasAllUsers(p)) && requiresPhishingResistantMfa(p); });
    checks.push({
      group: "baseline", weight: 10,
      score: phishResOn.length ? 1 : (phishResRo.length ? 0.5 : 0),
      status: phishResOn.length ? "ok" : "warn",
      title: "Phishing-resistant MFA for administrators",
      summary: phishResOn.length
        ? "Phishing-resistant authentication strength enforced by: " + phishResOn.map(nameOf).join(", ") + "."
        : (phishResRo.length ? "Phishing-resistant authentication strength is only in report-only: " + phishResRo.map(nameOf).join(", ") + "." : "No enabled policy requires the built-in Phishing-resistant MFA authentication strength (FIDO2/passkeys, Windows Hello for Business, or CBA) for admins."),
      fix: "Require the built-in Phishing-resistant MFA authentication strength (ID 00000000-0000-0000-0000-000000000004) for privileged administrator roles.",
      links: [
        { t: "Guide: Entra phishing-resistant MFA & passkeys", u: "guides/entra-phishing-resistant-mfa-passkeys.html" },
        { t: "Microsoft Learn: Authentication strengths", u: "https://learn.microsoft.com/en-us/entra/identity/authentication/concept-authentication-strengths" }
      ]
    });

    /* 7. Require MFA for all users (weight 12) */
    var allUserMfaOn = enabled.filter(function (p) { return hasAllUsers(p) && hasAllOrO365Apps(p) && requiresMfa(p); });
    var allUserMfaRo = reportOnly.filter(function (p) { return hasAllUsers(p) && hasAllOrO365Apps(p) && requiresMfa(p); });
    checks.push({
      group: "baseline", weight: 12,
      score: allUserMfaOn.length ? 1 : (allUserMfaRo.length ? 0.5 : 0),
      status: allUserMfaOn.length ? "ok" : (allUserMfaRo.length ? "warn" : "fail"),
      title: "Require MFA for all users",
      summary: allUserMfaOn.length
        ? "Covered by enabled policy: " + allUserMfaOn.map(nameOf).join(", ") + "."
        : (allUserMfaRo.length ? "Only in report-only mode: " + allUserMfaRo.map(nameOf).join(", ") + "." : "No enabled policy requires MFA for All users across All cloud apps (or Office 365)."),
      fix: "Enable an All-users MFA policy targeting All cloud apps (excluding emergency access accounts and any explicitly documented service accounts).",
      links: [
        { t: "Guide: Conditional Access baseline", u: "guides/conditional-access-baseline-report-only-to-enforced.html" },
        { t: "Recipe: Require MFA for Copilot & M365", u: "recipes/ca-require-mfa-copilot.html" }
      ]
    });

    /* 8. Block or restrict device code flow (weight 8) */
    var dcfOn = enabled.filter(function (p) { return hasDeviceCodeFlow(p) && isBlock(p); });
    var dcfRo = reportOnly.filter(function (p) { return hasDeviceCodeFlow(p) && isBlock(p); });
    checks.push({
      group: "baseline", weight: 8,
      score: dcfOn.length ? 1 : (dcfRo.length ? 0.5 : 0),
      status: dcfOn.length ? "ok" : "warn",
      title: "Block device code authentication flow",
      summary: dcfOn.length
        ? "Device code flow is blocked by enabled policy: " + dcfOn.map(nameOf).join(", ") + "."
        : (dcfRo.length ? "Device code flow block is currently report-only: " + dcfRo.map(nameOf).join(", ") + "." : "No enabled policy blocks conditions.authenticationFlows.transferMethods = deviceCodeFlow."),
      fix: "Create a Conditional Access policy targeting Authentication flows -> Device code flow with Grant = Block, and exclude only the specific accounts or devices that genuinely need it.",
      links: [
        { t: "Microsoft Learn: Authentication flows in Graph", u: "https://learn.microsoft.com/en-us/graph/api/resources/conditionalaccessauthenticationflows?view=graph-rest-1.0" },
        { t: "Microsoft Learn: Common Conditional Access policies", u: "https://learn.microsoft.com/en-us/entra/identity/conditional-access/concept-conditional-access-policy-common" }
      ]
    });

    /* 9. Device compliance / hybrid join enforcement (weight 6) */
    var devOn = enabled.filter(function (p) {
      var c = controlsOf(p);
      return c.indexOf("compliantdevice") >= 0 || c.indexOf("domainjoineddevice") >= 0 || c.indexOf("approvedapplication") >= 0 || c.indexOf("compliantapplication") >= 0;
    });
    checks.push({
      group: "hardening", weight: 6, score: devOn.length ? 1 : 0,
      status: devOn.length ? "ok" : "warn",
      title: "Managed or compliant device requirement",
      summary: devOn.length
        ? "Device compliance or app protection required by: " + devOn.map(nameOf).join(", ") + "."
        : "No enabled policy requires a compliant device, Microsoft Entra hybrid joined device, or Intune app protection policy.",
      fix: "Pair Intune compliance policies with Conditional Access so corporate data is only accessed from compliant devices or MAM-protected mobile apps.",
      links: [
        { t: "Guide: Intune Windows compliance & CA", u: "guides/intune-windows-compliance-require-compliant-device.html" },
        { t: "Recipe: Require compliant device for AI", u: "recipes/ca-compliant-device-ai.html" }
      ]
    });

    /* 10. Risk-based Conditional Access (info/warn, weight 5 — Entra ID P2 required) */
    var riskOn = enabled.filter(function (p) {
      var c = p.conditions || {};
      return arr(c.signInRiskLevels).length > 0 || arr(c.userRiskLevels).length > 0;
    });
    checks.push({
      group: "hardening", weight: 5, score: riskOn.length ? 1 : 0.5,
      status: riskOn.length ? "ok" : "info",
      title: "Risk-based policies (Sign-in & User risk)",
      summary: riskOn.length
        ? "Risk-based Conditional Access enabled on: " + riskOn.map(nameOf).join(", ") + "."
        : "No enabled sign-in risk or user risk policies found. (Requires Microsoft Entra ID P2 / Identity Protection.)",
      fix: "If licensed for Entra ID P2, add sign-in risk (require MFA) and high user risk (require secure password change / block) policies.",
      links: [
        { t: "Recipe: Risk-based Conditional Access", u: "recipes/ca-risk-based-ai.html" },
        { t: "Recipe: Risk remediation policies", u: "recipes/ca-managed-risk-remediation-policy.html" }
      ]
    });

    /* 11. Grant operator OR vs AND review & session controls (weight 4) */
    var orDeviceMfa = enabled.filter(function (p) {
      var g = p.grantControls || {};
      var c = controlsOf(p);
      return String(g.operator || "").toUpperCase() === "OR" && c.indexOf("mfa") >= 0 && (c.indexOf("compliantdevice") >= 0 || c.indexOf("domainjoineddevice") >= 0);
    });
    var hasSession = enabled.some(function (p) {
      var s = p.sessionControls;
      return s && (s.signInFrequency || s.persistentBrowser || s.cloudAppSecurity || s.applicationEnforcedRestrictions || s.continuousAccessEvaluation || s.secureSignInSession);
    });
    checks.push({
      group: "hardening", weight: 4,
      score: orDeviceMfa.length ? 0.5 : (hasSession ? 1 : 0.75),
      status: orDeviceMfa.length ? "warn" : (hasSession ? "ok" : "info"),
      title: "Grant operators (OR vs AND) & session controls",
      summary: orDeviceMfa.length
        ? orDeviceMfa.length + " enabled policy combines MFA with compliant/hybrid-joined device using OR — meaning an unmanaged device can satisfy the policy with MFA alone."
        : (hasSession ? "Session controls (e.g. sign-in frequency or browser persistence) are configured, and no risky MFA-OR-device combination was found." : "No MFA-OR-device operator issue found. Consider adding sign-in frequency or browser session controls for admin/unmanaged sessions."),
      details: orDeviceMfa.map(function (p, i) { return "Check operator (OR vs AND): " + nameOf(p, i); }),
      fix: "If you intend to require both MFA and a compliant device, set grantControls.operator to AND (or enforce MFA in a separate baseline policy).",
      links: [
        { t: "Recipe: Sign-in frequency for AI & admins", u: "recipes/ca-sign-in-frequency-ai.html" },
        { t: "Guide: Session controls for unmanaged devices", u: "guides/mdca-session-control-unmanaged-devices.html" }
      ]
    });

    /* 12. Large exclusion lists / scope creep (weight 3) */
    var largeExcl = [];
    enabled.forEach(function (p, idx) {
      var ex = getExclusions(p);
      if (ex.users.length > 10 || ex.groups.length > 5) {
        largeExcl.push(nameOf(p, idx) + " (" + ex.users.length + " users, " + ex.groups.length + " groups)");
      }
    });
    checks.push({
      group: "hardening", weight: 3, score: largeExcl.length ? 0.4 : 1,
      status: largeExcl.length ? "warn" : "ok",
      title: "Exclusion list hygiene (scope creep)",
      summary: largeExcl.length
        ? largeExcl.length + " enabled policy has a large number of excluded users (>10) or groups (>5)."
        : "No enabled policy has unusually large user (>10) or group (>5) exclusion lists.",
      details: largeExcl,
      fix: "Review exclusions quarterly, move temporary exceptions into time-bound groups, and keep break-glass exclusions separate from operational exceptions.",
      links: [{ t: "Recipe: Keep break-glass accounts out of CA", u: "recipes/ca-break-glass.html" }]
    });

    /* Total score */
    var maxW = 0, earned = 0;
    var counts = { ok: 0, warn: 0, fail: 0, info: 0 };
    checks.forEach(function (c) {
      counts[c.status] = (counts[c.status] || 0) + 1;
      maxW += c.weight;
      earned += c.weight * c.score;
    });
    var score = maxW ? Math.round(100 * earned / maxW) : 0;
    return {
      heading: policies.length + " Conditional Access " + (policies.length === 1 ? "policy" : "policies") + " reviewed",
      generated: new Date().toISOString(),
      score: score,
      grade: R.grade(score),
      counts: counts,
      checks: checks,
      inventory: policies.map(summarizePolicy)
    };
  }

  function reportHtml(rep) {
    var invRows = rep.inventory.map(function (r) {
      return "<tr><td>" + R.esc(r.name) + "</td><td>" + R.esc(r.state) + "</td><td>" + R.esc(r.scope) + "</td><td>" + r.exclusions + "</td><td>" + R.esc(r.controls) + "</td></tr>";
    }).join("");
    var extra = "<h2>Parsed policy inventory</h2><table><thead><tr><th>Display name</th><th>State</th><th>Target scope</th><th>Exclusions</th><th>Controls</th></tr></thead><tbody>" + invRows + "</tbody></table>";
    var base = R.reportHtml(rep, {
      kicker: "Conditional Access policy check",
      groups: GROUPS,
      next: [
        { t: "Guide: Conditional Access baseline (report-only to enforced)", u: "guides/conditional-access-baseline-report-only-to-enforced.html" },
        { t: "Recipe: Keep break-glass accounts out of CA", u: "recipes/ca-break-glass.html" },
        { t: "Microsoft 365 security self-assessment", u: "tools/m365-self-assessment/" }
      ],
      disclaimer: "Static JSON review generated locally in your browser. It does not query Microsoft Entra ID or evaluate group memberships, named locations, or effective sign-in outcomes."
    });
    return base.replace("<h2>Where to go next</h2>", extra + "<h2>Where to go next</h2>");
  }

  var API = {
    GROUPS: GROUPS,
    ADMIN_ROLES: ADMIN_ROLES,
    SAMPLE_POLICIES: SAMPLE_POLICIES,
    parsePolicies: parsePolicies,
    analyze: analyze,
    reportHtml: reportHtml
  };
  if (typeof module !== "undefined" && module.exports) { module.exports = API; return; }
  root.TRCaCheck = API;

  /* ================= browser UI ================= */
  var scriptEl = document.currentScript;
  var REL = (scriptEl && scriptEl.getAttribute("data-rel")) || "../../";

  function renderInventory(out, inv) {
    out.appendChild(R.el("h3", "sc-group", "Parsed policy inventory (" + inv.length + ")"));
    var wrap = R.el("div", "ca-tbl-wrap");
    var tbl = R.el("table", "ca-tbl");
    tbl.innerHTML = "<thead><tr><th>Display name</th><th>State</th><th>Target scope</th><th>Exclusions</th><th>Controls</th></tr></thead>";
    var tb = document.createElement("tbody");
    inv.forEach(function (r) {
      var tr = document.createElement("tr");
      var td1 = R.el("td", "", r.name);
      var td2 = document.createElement("td");
      var st = String(r.state || "").toLowerCase();
      var cls = st === "enabled" ? "ca-st-on" : (st === "enabledforreportingbutnotenforced" ? "ca-st-ro" : "ca-st-off");
      var label = st === "enabled" ? "Enabled" : (st === "enabledforreportingbutnotenforced" ? "Report-only" : (r.state || "Disabled"));
      td2.appendChild(R.el("span", "ca-st " + cls, label));
      tr.appendChild(td1);
      tr.appendChild(td2);
      tr.appendChild(R.el("td", "", r.scope));
      tr.appendChild(R.el("td", "", String(r.exclusions)));
      tr.appendChild(R.el("td", "", r.controls));
      tb.appendChild(tr);
    });
    tbl.appendChild(tb);
    wrap.appendChild(tbl);
    out.appendChild(wrap);
  }

  function init() {
    var form = document.getElementById("ca-form");
    var ta = document.getElementById("ca-json");
    var bg = document.getElementById("ca-bg");
    var fileIn = document.getElementById("ca-file");
    var sampleBtn = document.getElementById("ca-sample");
    var resetBtn = document.getElementById("ca-reset");
    var out = document.getElementById("ca-out");
    var status = document.getElementById("ca-status");
    if (!form || !ta || !out) return;

    function runCheck() {
      out.innerHTML = "";
      status.textContent = "";
      try {
        var rep = analyze(ta.value, { breakGlassIds: bg ? bg.value : "" });
        R.renderChecks(out, rep, {
          groups: GROUPS,
          scoreNote: "Static JSON review — verify group memberships and report-only sign-in logs in Entra before changing production."
        }, REL);
        renderInventory(out, rep.inventory);

        var bar = R.el("div", "mdc-bar sc-actions");
        var dl = R.el("button", "btn p", "Download HTML report");
        dl.type = "button";
        dl.addEventListener("click", function () { R.downloadHtml("conditional-access-check-" + rep.generated.slice(0, 10) + ".html", reportHtml(rep)); });
        bar.appendChild(dl);
        out.appendChild(bar);
        status.textContent = "Checked " + rep.inventory.length + " " + (rep.inventory.length === 1 ? "policy" : "policies") + " · Grade " + rep.grade + " (" + rep.score + "/100).";
        out.focus();
      } catch (e) {
        var err = R.el("p", "sc-err", e.message || "Could not parse Conditional Access JSON.");
        out.appendChild(err);
        status.textContent = "";
      }
    }

    form.addEventListener("submit", function (ev) { ev.preventDefault(); runCheck(); });

    if (sampleBtn) {
      sampleBtn.addEventListener("click", function () {
        ta.value = JSON.stringify(SAMPLE_POLICIES, null, 2);
        if (bg) bg.value = "11111111-1111-1111-1111-111111111111";
        runCheck();
      });
    }

    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        ta.value = "";
        if (bg) bg.value = "";
        if (fileIn) fileIn.value = "";
        out.innerHTML = "";
        status.textContent = "";
      });
    }

    if (fileIn) {
      fileIn.addEventListener("change", function () {
        var f = fileIn.files && fileIn.files[0];
        if (!f) return;
        var reader = new FileReader();
        reader.onload = function () { ta.value = String(reader.result || ""); runCheck(); };
        reader.readAsText(f);
      });
    }
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})(typeof window !== "undefined" ? window : globalThis);
