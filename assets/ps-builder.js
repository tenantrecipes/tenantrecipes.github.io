/* UX Pack 3: PowerShell & Graph Snippet Builder (/tools/powershell-builder.html). 100% client-side.
   Every cmdlet and parameter below is taken from fact-checked code in this repository or verified on Microsoft Learn
   (see the Sources section on the page). Read-only cmdlets have no -WhatIf; only Set-MgUserLicense offers it. */
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  if (!$("psb-form")) return;

  function q(s) { return "'" + String(s).replace(/'/g, "''") + "'"; }

  var RECIPES = [
    { id: "connect", name: "Connect to Microsoft Graph", scopes: [],
      opts: [
        { id: "scopes", type: "checks", label: "Delegated scopes (-Scopes)", choices: [
          ["User.Read.All", true], ["Organization.Read.All", false], ["Policy.Read.All", false], ["Directory.Read.All", false],
          ["DeviceManagementManagedDevices.Read.All", false], ["AuditLog.Read.All", false], ["Reports.Read.All", false]], custom: true }
      ],
      build: function (o, c) {
        c.push(connectLine(o.scopes, o));
      },
      notes: ["Connect-MgGraph asks for consent to the listed delegated scopes the first time."] },
    { id: "ca", name: "List Conditional Access policies", scopes: ["Policy.Read.All"],
      opts: [
        { id: "excl", type: "check", label: "Include excluded groups (check emergency access exclusions)", def: true },
        { id: "state", type: "select", label: "Only policies in state", choices: [["", "All states"], ["enabled", "On (enabled)"], ["enabledForReportingButNotEnforced", "Report-only"], ["disabled", "Off (disabled)"]] },
        { id: "csv", type: "check", label: "Export to CSV", def: false }
      ],
      build: function (o, c) {
        var cols = ["DisplayName", "State"];
        if (o.excl) cols.push("@{n='ExcludedGroups';e={$_.Conditions.Users.ExcludeGroups}}");
        var cmd = "Get-MgIdentityConditionalAccessPolicy";
        var pipe = [];
        if (o.state) pipe.push("Where-Object State -eq " + q(o.state));
        pipe.push("Select-Object " + cols.join(", "));
        if (o.csv) pipe.push("Export-Csv .\\conditional-access-policies.csv -NoTypeInformation -Encoding UTF8");
        c.push(cmd + " |");
        pipe.forEach(function (p, i) { c.push("  " + p + (i < pipe.length - 1 ? " |" : "")); });
      },
      notes: ["Every policy in State 'enabled' should list the emergency access group's object ID under ExcludedGroups."] },
    { id: "intune", name: "Export Intune managed devices", scopes: ["DeviceManagementManagedDevices.Read.All"],
      opts: [
        { id: "comp", type: "select", label: "Compliance state filter", choices: [["", "All devices"], ["noncompliant", "Non-compliant"], ["compliant", "Compliant"], ["inGracePeriod", "In grace period"], ["conflict", "Conflict"], ["error", "Error"], ["unknown", "Unknown"]] },
        { id: "csv", type: "check", label: "Export to CSV (otherwise table)", def: true }
      ],
      build: function (o, c) {
        var cmd = "Get-MgDeviceManagementManagedDevice -All";
        if (o.comp) cmd += " -Filter " + q("complianceState eq '" + o.comp + "'");
        c.push(cmd + " |");
        c.push("  Select-Object DeviceName, UserPrincipalName, OperatingSystem, OsVersion, ComplianceState, LastSyncDateTime |");
        c.push("  Sort-Object LastSyncDateTime |");
        c.push(o.csv ? "  Export-Csv .\\intune-devices.csv -NoTypeInformation -Encoding UTF8" : "  Format-Table -AutoSize");
      },
      notes: ["An old LastSyncDateTime points to a check-in problem rather than a setting problem."] },
    { id: "mfa", name: "Find users without MFA registration", scopes: ["AuditLog.Read.All"],
      opts: [
        { id: "admins", type: "check", label: "Only users with an admin role (IsAdmin)", def: false },
        { id: "csv", type: "check", label: "Export to CSV", def: true }
      ],
      build: function (o, c) {
        c.push("Get-MgReportAuthenticationMethodUserRegistrationDetail -All " + "\u0060");
        c.push("    -Filter " + q("isMfaRegistered eq false") + " |");
        if (o.admins) c.push("  Where-Object IsAdmin |");
        c.push("  Select-Object UserPrincipalName, IsAdmin, IsMfaRegistered, IsMfaCapable, " + "\u0060");
        c.push("    @{n='Methods';e={ $_.MethodsRegistered -join ';' }}" + (o.csv ? " |" : ""));
        if (o.csv) c.push("  Export-Csv .\\users-without-mfa.csv -NoTypeInformation -Encoding UTF8");
      },
      notes: ["isMfaRegistered tells whether the user has registered a strong authentication method; the report reflects registration, not what was used at the last sign-in.",
              "Reading the registration report needs AuditLog.Read.All and a supported admin role, for example Reports Reader or Security Reader."] },
    { id: "licenses", name: "Check license consumption (subscribed SKUs)", scopes: ["Organization.Read.All"],
      opts: [
        { id: "avail", type: "check", label: "Add an Available column (enabled minus consumed)", def: true },
        { id: "csv", type: "check", label: "Export to CSV", def: false }
      ],
      build: function (o, c) {
        var cols = ["SkuPartNumber", "ConsumedUnits", "@{n='Enabled';e={$_.PrepaidUnits.Enabled}}"];
        if (o.avail) cols.push("@{n='Available';e={$_.PrepaidUnits.Enabled - $_.ConsumedUnits}}");
        c.push("Get-MgSubscribedSku |");
        c.push("  Select-Object " + cols.join(", ") + " |");
        c.push(o.csv ? "  Export-Csv .\\license-consumption.csv -NoTypeInformation -Encoding UTF8" : "  Format-Table -AutoSize");
      },
      notes: ["ConsumedUnits is the number of assigned licenses; PrepaidUnits.Enabled is the number purchased."] },
    { id: "assign", name: "Assign a license to a user", scopes: ["User.ReadWrite.All", "Organization.Read.All"],
      opts: [
        { id: "user", type: "text", label: "User (UPN or object ID)", def: "user@contoso.com" },
        { id: "sku", type: "text", label: "SKU ID (GUID)", def: "<SkuId>" },
        { id: "whatif", type: "check", label: "Add -WhatIf (show what would happen, change nothing)", def: true }
      ],
      build: function (o, c) {
        c.push("# Find SKU IDs: Get-MgSubscribedSku | Select-Object SkuPartNumber, SkuId");
        c.push("# The user needs a usage location, for example: Update-MgUser -UserId " + q(o.user || "user@contoso.com") + " -UsageLocation SE");
        c.push("Set-MgUserLicense -UserId " + q(o.user || "user@contoso.com") + " -AddLicenses @{SkuId=" + q(o.sku || "<SkuId>") + "} -RemoveLicenses @()" + (o.whatif ? " -WhatIf" : ""));
      },
      notes: ["License assignment is a write operation. Keep -WhatIf until you have checked the output."] }
  ];

  function connectLine(scopes, o) {
    var s = "Connect-MgGraph";
    if (scopes && scopes.length) s += " -Scopes " + scopes.map(q).join(",");
    if (o.tenant && o.tenant.trim()) s += " -TenantId " + q(o.tenant.trim());
    if (o.devicecode) s += " -UseDeviceCode";
    if (o.nowelcome) s += " -NoWelcome";
    return s;
  }

  var sel = $("psb-recipe"), optsBox = $("psb-opts");
  RECIPES.forEach(function (r) { var op = document.createElement("option"); op.value = r.id; op.textContent = r.name; sel.appendChild(op); });

  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    if (text !== undefined) e.textContent = text;
    return e;
  }

  function renderOpts() {
    status("");
    var r = RECIPES.filter(function (x) { return x.id === sel.value; })[0];
    while (optsBox.firstChild) optsBox.removeChild(optsBox.firstChild);
    // Common connection options
    var conn = el("fieldset", { "class": "p3-fs" });
    conn.appendChild(el("legend", {}, "Connection"));
    [["psb-tenant", "tenant", "Tenant ID or domain (-TenantId, optional)", "text"],
     ["psb-devicecode", "devicecode", "Device code sign-in (-UseDeviceCode)", "check"],
     ["psb-nowelcome", "nowelcome", "Hide the welcome message (-NoWelcome)", "check"]].forEach(function (f) {
      if (f[3] === "text") {
        var w = el("div", { "class": "ap-f" });
        w.appendChild(el("label", { "for": f[0] }, f[2]));
        w.appendChild(el("input", { type: "text", id: f[0], "data-opt": f[1], spellcheck: "false", placeholder: "contoso.onmicrosoft.com" }));
        conn.appendChild(w);
      } else {
        var l = el("label", { "class": "p3-check" });
        var cb = el("input", { type: "checkbox", id: f[0], "data-opt": f[1] });
        l.appendChild(cb); l.appendChild(document.createTextNode(" " + f[2]));
        conn.appendChild(l);
      }
    });
    if (r.id !== "connect") optsBox.appendChild(conn); else optsBox.appendChild(conn);
    r.opts.forEach(function (op) {
      var id = "psb-o-" + op.id;
      if (op.type === "check") {
        var l = el("label", { "class": "p3-check" });
        var cb = el("input", { type: "checkbox", id: id, "data-opt": op.id });
        cb.checked = !!op.def;
        l.appendChild(cb); l.appendChild(document.createTextNode(" " + op.label));
        optsBox.appendChild(l);
      } else if (op.type === "select") {
        var w = el("div", { "class": "ap-f" });
        w.appendChild(el("label", { "for": id }, op.label));
        var s = el("select", { id: id, "data-opt": op.id });
        op.choices.forEach(function (c) { var o = el("option", { value: c[0] }, c[1]); s.appendChild(o); });
        w.appendChild(s); optsBox.appendChild(w);
      } else if (op.type === "text") {
        var w2 = el("div", { "class": "ap-f" });
        w2.appendChild(el("label", { "for": id }, op.label));
        var inp = el("input", { type: "text", id: id, "data-opt": op.id, spellcheck: "false" });
        inp.value = op.def || "";
        w2.appendChild(inp); optsBox.appendChild(w2);
      } else if (op.type === "checks") {
        var fs = el("fieldset", { "class": "p3-fs" });
        fs.appendChild(el("legend", {}, op.label));
        op.choices.forEach(function (c, i) {
          var l2 = el("label", { "class": "p3-check" });
          var cb2 = el("input", { type: "checkbox", "data-scope": c[0] });
          cb2.checked = c[1];
          l2.appendChild(cb2); l2.appendChild(document.createTextNode(" " + c[0]));
          fs.appendChild(l2);
        });
        if (op.custom) {
          var w3 = el("div", { "class": "ap-f" });
          w3.appendChild(el("label", { "for": "psb-custom-scope" }, "Other scopes (comma-separated)"));
          w3.appendChild(el("input", { type: "text", id: "psb-custom-scope", "data-opt": "customscopes", spellcheck: "false" }));
          fs.appendChild(w3);
        }
        optsBox.appendChild(fs);
      }
    });
    generate();
  }

  function readOpts() {
    var o = {};
    optsBox.querySelectorAll("[data-opt]").forEach(function (x) {
      o[x.getAttribute("data-opt")] = x.type === "checkbox" ? x.checked : x.value;
    });
    o.scopelist = Array.prototype.filter.call(optsBox.querySelectorAll("[data-scope]"), function (x) { return x.checked; })
      .map(function (x) { return x.getAttribute("data-scope"); });
    if (o.customscopes) o.customscopes.split(",").forEach(function (s) { s = s.trim(); if (s && o.scopelist.indexOf(s) < 0) o.scopelist.push(s); });
    return o;
  }

  function generate() {
    var r = RECIPES.filter(function (x) { return x.id === sel.value; })[0];
    var o = readOpts();
    var lines = ["# " + r.name + " - generated by Tenant Recipes (review before running)"];
    if (r.id === "connect") {
      r.build({ scopes: o.scopelist, tenant: o.tenant, devicecode: o.devicecode, nowelcome: o.nowelcome }, lines);
    } else {
      lines.push(connectLine(r.scopes, o));
      lines.push("");
      r.build(o, lines);
    }
    $("psb-code").textContent = lines.join("\n") + "\n";
    var nb = $("psb-notes");
    while (nb.firstChild) nb.removeChild(nb.firstChild);
    var scopes = r.id === "connect" ? o.scopelist : r.scopes;
    var p = el("p", { "class": "fine" }, "Delegated scopes used: " + (scopes.length ? scopes.join(", ") : "none selected") + ".");
    nb.appendChild(p);
    if (r.notes && r.notes.length) {
      var ul = el("ul");
      r.notes.forEach(function (n) { ul.appendChild(el("li", {}, n)); });
      nb.appendChild(ul);
    }
  }

  sel.addEventListener("change", renderOpts);
  optsBox.addEventListener("input", generate);
  optsBox.addEventListener("change", generate);
  $("psb-form").addEventListener("submit", function (ev) { ev.preventDefault(); });

  function status(msg) { $("psb-status").textContent = msg; }
  $("psb-copy").addEventListener("click", function () {
    var btn = $("psb-copy"), label = btn.textContent;
    var ok = function () { btn.textContent = "Copied"; setTimeout(function () { btn.textContent = label; }, 1500); };
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText($("psb-code").textContent).then(ok, function () { status("Copy failed."); });
    else status("Clipboard not available; select the script and copy it manually.");
  });
  $("psb-download").addEventListener("click", function () {
    var blob = new Blob(["\uFEFF" + $("psb-code").textContent.replace(/\n/g, "\r\n")], { type: "text/plain;charset=utf-8" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "tenant-recipes-" + sel.value + ".ps1";
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
    status("Downloaded " + a.download + ".");
  });

  renderOpts();
})();
