/* UX Pack 4: Azure Resource Naming Generator (/tools/azure-naming.html). 100% client-side.
   Abbreviations: Microsoft Cloud Adoption Framework "Abbreviation recommendations for Azure resources".
   Name rules: "Naming rules and restrictions for Azure resources" (Microsoft Learn). */
(function () {
  "use strict";
  var T = window.TRP4, $ = T.$;
  var dataEl = $("an-data");
  if (!dataEl) return;
  var TYPES = JSON.parse(dataEl.textContent).types;
  var NOHYPHEN = { st: 1, cr: 1 };

  function clean(s) { return String(s || "").trim().toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, ""); }

  function build(t, c) {
    var parts = [t.abbr, c.workload];
    if (c.component) parts.push(c.component);
    if (c.env) parts.push(c.env);
    if (c.region) parts.push(c.region);
    if (c.instance && t.instance) parts.push(c.instance);
    var name;
    if (NOHYPHEN[t.abbr]) name = parts.join("").replace(/-/g, "");
    else name = parts.join("-");
    if (!t.upper) name = name.toLowerCase();
    return name;
  }

  function check(t, name) {
    var issues = [];
    if (name.length < t.min) issues.push("Too short: " + name.length + " characters, minimum " + t.min + ".");
    if (name.length > t.max) issues.push("Too long: " + name.length + " characters, maximum " + t.max + ".");
    var re = new RegExp(t.re);
    if (!re.test(name)) issues.push("Invalid characters or format. Allowed: " + t.allowed + ".");
    if (t.noDoubleHyphen && name.indexOf("--") >= 0) issues.push("Consecutive hyphens are not allowed.");
    return issues;
  }

  function ctx() {
    var inst = parseInt($("an-instance").value, 10);
    return {
      workload: clean($("an-workload").value),
      component: clean($("an-component").value),
      env: $("an-env").value,
      region: $("an-region").value,
      instance: isNaN(inst) || inst < 1 ? "001" : ("00" + inst).slice(-3)
    };
  }

  function selected() {
    return TYPES.filter(function (t) { var cb = document.querySelector('[data-an-type="' + t.key + '"]'); return cb && cb.checked; });
  }

  function render() {
    var c = ctx();
    var tb = $("an-rows");
    T.clear(tb);
    var bad = 0, rows = selected();
    if (!c.workload) { T.setStatus("an-status", "Enter a workload, application or project name.", "warn"); }
    rows.forEach(function (t) {
      var name = build(t, c);
      var issues = c.workload ? check(t, name) : ["Workload name is empty."];
      if (issues.length) bad++;
      var tr = T.el("tr", issues.length ? "an-bad" : "an-ok");
      var th = T.el("th"); th.scope = "row";
      th.appendChild(document.createTextNode(t.name));
      th.appendChild(T.el("div", "fine", t.provider));
      tr.appendChild(th);
      var td = T.el("td"); td.appendChild(T.el("code", "an-name", name)); tr.appendChild(td);
      var b = T.el("td");
      var btn = T.el("button", "p4-copybtn", "Copy"); btn.type = "button"; btn.setAttribute("data-an-copy", name);
      btn.setAttribute("aria-label", "Copy " + name);
      b.appendChild(btn); tr.appendChild(b);
      var s = T.el("td");
      s.appendChild(T.el("span", issues.length ? "an-st-bad" : "an-st-ok", issues.length ? "Check" : "Valid"));
      s.appendChild(T.el("div", "fine", name.length + " chars · " + t.min + "–" + t.max + " · " + t.allowed + (t.scope ? " · unique: " + t.scope : "")));
      issues.forEach(function (m) { if (m.indexOf("chars") !== 0) s.appendChild(T.el("div", "an-issue", m)); });
      tr.appendChild(s);
      tb.appendChild(tr);
    });
    if (c.workload) T.setStatus("an-status", rows.length + " name" + (rows.length === 1 ? "" : "s") + " generated" + (bad ? ", " + bad + " need attention." : ", all pass the naming rules."), bad ? "warn" : "ok");
  }

  function allText() {
    return selected().map(function (t) { return t.name + "\t" + build(t, ctx()); }).join("\n");
  }

  $("an-form").addEventListener("input", render);
  $("an-form").addEventListener("change", render);
  $("an-form").addEventListener("submit", function (e) { e.preventDefault(); render(); });
  $("an-rows").addEventListener("click", function (ev) {
    var b = ev.target.closest("[data-an-copy]");
    if (b) T.copyText(b.getAttribute("data-an-copy"), b, "an-status", b.getAttribute("data-an-copy"));
  });
  $("an-copy-all").addEventListener("click", function () { T.copyText(allText(), $("an-copy-all"), "an-status", "All names"); });
  $("an-download").addEventListener("click", function () {
    var csv = "Resource type,Name\n" + selected().map(function (t) { return '"' + t.name.replace(/"/g, '""') + '","' + build(t, ctx()) + '"'; }).join("\n") + "\n";
    T.download("azure-names-" + (ctx().workload || "workload") + ".csv", csv, "text/csv");
    T.setStatus("an-status", "CSV downloaded.", "ok");
  });
  $("an-all").addEventListener("click", function () { document.querySelectorAll("[data-an-type]").forEach(function (cb) { cb.checked = true; }); render(); });
  $("an-none").addEventListener("click", function () { document.querySelectorAll("[data-an-type]").forEach(function (cb) { cb.checked = false; }); render(); });
  render();
})();
