/* UX Pack 4: Configuration Generator & Conditional Access Policy Builder (/tools/config-generator.html).
   100% client-side. Output shapes follow the Microsoft Graph v1.0 conditionalAccessPolicy resource and the
   New-MgIdentityConditionalAccessPolicy -BodyParameter examples on Microsoft Learn. */
(function () {
  "use strict";
  var T = window.TRP4, $ = T.$;
  if (!$("cg-form")) return;
  var STRENGTH = {
    mfa: { id: "00000000-0000-0000-0000-000000000002", name: "Multifactor authentication" },
    passwordless: { id: "00000000-0000-0000-0000-000000000003", name: "Passwordless MFA" },
    phish: { id: "00000000-0000-0000-0000-000000000004", name: "Phishing-resistant MFA" }
  };
  /* 14 roles Microsoft lists in "Require phishing-resistant multifactor authentication for administrators" */
  var ADMIN_ROLES = [
    ["Global Administrator", "62e90394-69f5-4237-9190-012177145e10"],
    ["Application Administrator", "9b895d92-2cd3-44c7-9d02-a6ac2d5ea5c3"],
    ["Authentication Administrator", "c4e39bd9-1100-46d3-8c65-fb160da0071f"],
    ["Billing Administrator", "b0f54661-2d74-4c50-afa3-1ec803f12efe"],
    ["Cloud Application Administrator", "158c047a-c907-4556-b7ef-446551a6b5f7"],
    ["Conditional Access Administrator", "b1be1c3e-b65d-4f19-8427-f6fa0d97feb9"],
    ["Exchange Administrator", "29232cdf-9323-42fd-ade2-1d097af3e4de"],
    ["Helpdesk Administrator", "729827e3-9c14-49f7-bb1b-9608f156bbb8"],
    ["Password Administrator", "966707d0-3269-4727-9be2-8c3a10f19b9d"],
    ["Privileged Authentication Administrator", "7be44c8a-adaf-4e2a-84d6-ab2649e08a13"],
    ["Privileged Role Administrator", "e8611ab8-c189-46e8-94e1-60213ab1f814"],
    ["Security Administrator", "194ae4cb-b126-40b2-bd5b-6091b380977d"],
    ["SharePoint Administrator", "f28a1f50-f6e7-4571-818b-6a12f2af6b6c"],
    ["User Administrator", "fe930be7-5e62-47db-91af-98c3a49a38b1"]
  ];
  var PRESETS = {
    "mfa-all": { name: "CA001: Require MFA for all users", target: "all", grant: "mfa", legacy: false, apps: "all", loc: "any" },
    "block-legacy": { name: "CA002: Block legacy authentication", target: "all", grant: "block", legacy: true, apps: "all", loc: "any" },
    "compliant-admins": { name: "CA003: Require compliant device for admins", target: "admins", grant: "compliant", legacy: false, apps: "all", loc: "any" },
    "phish-admins": { name: "CA004: Require phishing-resistant MFA for admins", target: "admins", grant: "phish", legacy: false, apps: "all", loc: "any" }
  };
  var fmt = "json";

  function val(id) { var e = $(id); return e ? e.value.trim() : ""; }
  function checked(id) { var e = $(id); return !!(e && e.checked); }
  function radio(name) { var e = document.querySelector('input[name="' + name + '"]:checked'); return e ? e.value : ""; }
  function ids(s) { return s.split(/[\s,;]+/).map(function (x) { return x.trim(); }).filter(Boolean); }

  function build() {
    var errors = [], warns = [];
    var tenant = val("cg-tenant");
    if (tenant && !T.GUID.test(tenant) && !/^[a-z0-9.-]+\.[a-z]{2,}$/i.test(tenant)) errors.push("Tenant ID must be a GUID or a verified domain such as contoso.onmicrosoft.com.");
    var name = val("cg-name");
    if (!name) errors.push("Enter a policy name.");
    var target = radio("cg-target");
    var users = { };
    if (target === "all") users.includeUsers = ["All"];
    else if (target === "admins") users.includeRoles = ADMIN_ROLES.map(function (r) { return r[1]; });
    else if (target === "group") {
      var g = ids(val("cg-groups"));
      if (!g.length) errors.push("Enter at least one target group object ID.");
      g.forEach(function (x) { if (!T.GUID.test(x)) errors.push("Target group ID is not a GUID: " + x); });
      users.includeGroups = g;
    } else {
      var u = ids(val("cg-users"));
      if (!u.length) errors.push("Enter at least one target user object ID.");
      u.forEach(function (x) { if (!T.GUID.test(x)) errors.push("Target user ID is not a GUID: " + x); });
      users.includeUsers = u;
    }
    var excl = [];
    if (checked("cg-bg-on")) {
      var bg = val("cg-bg");
      if (!bg) warns.push("No break-glass group ID entered: the placeholder 00000000-... is used. Replace it before you create the policy.");
      else if (!T.GUID.test(bg)) errors.push("Break-glass group ID is not a GUID.");
      excl.push(bg || "00000000-0000-0000-0000-000000000000");
    } else {
      warns.push("No break-glass exclusion: a misconfigured policy can lock out every administrator. Microsoft recommends excluding emergency access accounts from policies that block or restrict access.");
    }
    ids(val("cg-excl")).forEach(function (x) { if (!T.GUID.test(x)) errors.push("Extra excluded group ID is not a GUID: " + x); else excl.push(x); });
    if (excl.length) users.excludeGroups = excl;

    var legacy = checked("cg-legacy");
    var conditions = {
      clientAppTypes: legacy ? ["exchangeActiveSync", "other"] : ["all"],
      applications: { includeApplications: ["All"] },
      users: users
    };
    var loc = radio("cg-loc");
    if (loc === "only-untrusted") conditions.locations = { includeLocations: ["All"], excludeLocations: ["AllTrusted"] };
    if (loc === "named") {
      var nl = ids(val("cg-named"));
      if (!nl.length) errors.push("Enter at least one named location ID.");
      nl.forEach(function (x) { if (!T.GUID.test(x)) errors.push("Named location ID is not a GUID: " + x); });
      conditions.locations = { includeLocations: nl };
    }
    var grantKey = radio("cg-grant");
    var grant;
    if (legacy && grantKey !== "block") warns.push("Legacy authentication clients can't complete MFA or device checks, so policies for legacy clients normally block access.");
    if (grantKey === "block") grant = { operator: "OR", builtInControls: ["block"] };
    else if (grantKey === "compliant") {
      grant = checked("cg-hybrid") ? { operator: "OR", builtInControls: ["compliantDevice", "domainJoinedDevice"] } : { operator: "OR", builtInControls: ["compliantDevice"] };
    } else if (grantKey === "mfa-builtin") grant = { operator: "OR", builtInControls: ["mfa"] };
    else grant = { operator: "OR", authenticationStrength: { id: STRENGTH[grantKey].id } };

    var state = radio("cg-state");
    if (state === "enabled") warns.push("State is On: the policy is enforced as soon as it is created. Test in report-only mode first.");
    var policy = { displayName: name || "", state: state, conditions: conditions, grantControls: grant };
    var freq = val("cg-freq");
    if (freq) {
      if (grantKey === "block") warns.push("Session controls are ignored because the grant blocks access.");
      else policy.sessionControls = { signInFrequency: { isEnabled: true, type: freq === "hours" ? "hours" : "days", value: 1, frequencyInterval: "timeBased" } };
    }
    if (target === "admins") warns.push("Conditional Access applies to built-in roles assigned at directory scope, not to custom roles or roles scoped to an administrative unit.");
    if (grantKey === "compliant") warns.push("Create and assign an Intune compliance policy first, and make sure pilot devices are compliant, or targeted users are blocked.");
    if (grantKey === "phish") warns.push("Make sure every targeted admin has registered a phishing-resistant method (passkey/FIDO2, Windows Hello for Business or certificate-based authentication) first.");
    return { policy: policy, tenant: tenant, errors: errors, warns: warns, target: target };
  }

  function toJson(p) { return JSON.stringify(p, null, 2); }

  function yScalar(v) {
    if (typeof v === "number" || typeof v === "boolean") return String(v);
    var s = String(v);
    if (/^[A-Za-z0-9_][A-Za-z0-9_ .\/-]*$/.test(s) && !/^(yes|no|true|false|null|on|off)$/i.test(s)) return s;
    return JSON.stringify(s);
  }
  function yaml(v, indent) {
    var pad = new Array(indent + 1).join(" "), out = [];
    if (Array.isArray(v)) {
      v.forEach(function (x) {
        if (x && typeof x === "object") {
          var sub = yaml(x, indent + 2).split("\n");
          out.push(pad + "- " + sub[0].slice(indent + 2));
          for (var i = 1; i < sub.length; i++) out.push(sub[i]);
        } else out.push(pad + "- " + yScalar(x));
      });
    } else {
      Object.keys(v).forEach(function (k) {
        var x = v[k];
        if (x && typeof x === "object" && (Array.isArray(x) ? x.length : Object.keys(x).length)) {
          out.push(pad + k + ":");
          out.push(yaml(x, indent + 2));
        } else if (x && typeof x === "object") out.push(pad + k + ": " + (Array.isArray(x) ? "[]" : "{}"));
        else out.push(pad + k + ": " + yScalar(x));
      });
    }
    return out.join("\n");
  }
  function toYaml(r) {
    var head = "# Declarative Conditional Access policy spec (Microsoft Graph conditionalAccessPolicy properties)\n";
    if (r.tenant) head += "# Tenant: " + r.tenant + "\n";
    if (r.target === "admins") head += "# includeRoles: the 14 administrator roles Microsoft lists for the admin phishing-resistant MFA policy\n";
    return head + yaml(r.policy, 0) + "\n";
  }

  function psValue(v, indent) {
    var pad = new Array(indent + 1).join(" "), inner = new Array(indent + 3).join(" ");
    if (Array.isArray(v)) {
      if (!v.length) return "@()";
      return "@(\n" + v.map(function (x) { return inner + psValue(x, indent + 2) }).join("\n") + "\n" + pad + ")";
    }
    if (v && typeof v === "object") {
      var keys = Object.keys(v);
      return "@{\n" + keys.map(function (k) { return inner + k + " = " + psValue(v[k], indent + 2) }).join("\n") + "\n" + pad + "}";
    }
    if (typeof v === "number" || typeof v === "boolean") return String(v);
    return '"' + String(v).replace(/`/g, "``").replace(/\$/g, "`$").replace(/"/g, "`\"") + '"';
  }
  function toPs(r) {
    var L = [];
    L.push("# Creates one Conditional Access policy. Review it, and start in report-only mode.");
    L.push("# Required delegated permissions: Policy.Read.All and Policy.ReadWrite.ConditionalAccess");
    L.push("Import-Module Microsoft.Graph.Identity.SignIns");
    L.push("Connect-MgGraph -Scopes 'Policy.Read.All', 'Policy.ReadWrite.ConditionalAccess'" + (r.tenant ? " -TenantId '" + r.tenant.replace(/'/g, "") + "'" : ""));
    L.push("");
    L.push("$params = " + psValue(r.policy, 0));
    L.push("");
    L.push("# -WhatIf shows what would happen without creating the policy");
    L.push("New-MgIdentityConditionalAccessPolicy -BodyParameter $params -WhatIf");
    L.push("# Remove -WhatIf to create the policy");
    L.push("# New-MgIdentityConditionalAccessPolicy -BodyParameter $params");
    return L.join("\n") + "\n";
  }

  function render() {
    var r = build();
    var text = fmt === "json" ? toJson(r.policy) + "\n" : fmt === "yaml" ? toYaml(r) : toPs(r);
    $("cg-code").textContent = r.errors.length ? "" : text;
    $("cg-out").setAttribute("data-lang-label", fmt === "json" ? "JSON" : fmt === "yaml" ? "YAML" : "PowerShell");
    var msgs = T.$("cg-msgs");
    T.clear(msgs);
    r.errors.forEach(function (m) { msgs.appendChild(T.el("li", "p4-msg-err", m)); });
    r.warns.forEach(function (m) { msgs.appendChild(T.el("li", "p4-msg-warn", m)); });
    if (r.errors.length) T.setStatus("cg-status", r.errors.length + " problem" + (r.errors.length === 1 ? "" : "s") + " to fix before the output is valid.", "err");
    else T.setStatus("cg-status", "Output updated (" + fmt.toUpperCase() + ")." + (r.warns.length ? " Check the notes below." : ""), r.warns.length ? "warn" : "ok");
    $("cg-request").textContent = "POST https://graph.microsoft.com/v1.0/identity/conditionalAccess/policies";
    return r;
  }

  function setRadio(name, value) { var e = document.querySelector('input[name="' + name + '"][value="' + value + '"]'); if (e) e.checked = true; }
  function applyPreset(key) {
    var p = PRESETS[key];
    if (!p) return;
    $("cg-name").value = p.name;
    setRadio("cg-target", p.target);
    setRadio("cg-grant", p.grant);
    $("cg-legacy").checked = p.legacy;
    setRadio("cg-loc", "any");
    setRadio("cg-state", "enabledForReportingButNotEnforced");
    $("cg-bg-on").checked = true;
    $("cg-hybrid").checked = false;
    $("cg-freq").value = "";
    syncDisabled();
    render();
  }
  function syncDisabled() {
    var t = radio("cg-target");
    $("cg-groups").disabled = t !== "group";
    $("cg-users").disabled = t !== "users";
    $("cg-bg").disabled = !checked("cg-bg-on");
    $("cg-named").disabled = radio("cg-loc") !== "named";
    $("cg-hybrid").disabled = radio("cg-grant") !== "compliant";
  }

  $("cg-form").addEventListener("input", function () { syncDisabled(); render(); });
  $("cg-form").addEventListener("change", function () { syncDisabled(); render(); });
  $("cg-form").addEventListener("submit", function (ev) { ev.preventDefault(); render(); });
  document.querySelectorAll("[data-cg-preset]").forEach(function (b) {
    b.addEventListener("click", function () { applyPreset(b.getAttribute("data-cg-preset")); });
  });
  var tabs = Array.prototype.slice.call(document.querySelectorAll("[data-cg-fmt]"));
  function selectFmt(b) {
    fmt = b.getAttribute("data-cg-fmt");
    tabs.forEach(function (x) { var on = x === b; x.setAttribute("aria-selected", on ? "true" : "false"); x.tabIndex = on ? 0 : -1; });
    $("cg-panel").setAttribute("aria-labelledby", b.id);
    render();
  }
  tabs.forEach(function (b, i) {
    b.addEventListener("click", function () { selectFmt(b); });
    b.addEventListener("keydown", function (ev) {
      var j = ev.key === "ArrowRight" ? i + 1 : ev.key === "ArrowLeft" ? i - 1 : ev.key === "Home" ? 0 : ev.key === "End" ? tabs.length - 1 : -1;
      if (j < 0 && j !== 0) return;
      ev.preventDefault();
      j = (j + tabs.length) % tabs.length;
      tabs[j].focus(); selectFmt(tabs[j]);
    });
  });
  $("cg-copy").addEventListener("click", function () {
    var t = $("cg-code").textContent;
    if (!t) { T.setStatus("cg-status", "Nothing to copy: fix the problems listed below.", "warn"); return; }
    T.copyText(t, $("cg-copy"), "cg-status", fmt.toUpperCase() + " output");
  });
  $("cg-download").addEventListener("click", function () {
    var t = $("cg-code").textContent;
    if (!t) { T.setStatus("cg-status", "Nothing to download: fix the problems listed below.", "warn"); return; }
    var ext = fmt === "json" ? "json" : fmt === "yaml" ? "yaml" : "ps1";
    T.download(T.slug(val("cg-name")) + "." + ext, t, fmt === "json" ? "application/json" : "text/plain");
    T.setStatus("cg-status", "Downloaded " + T.slug(val("cg-name")) + "." + ext, "ok");
  });
  syncDisabled();
  render();
})();
