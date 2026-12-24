/* UX Pack 4: interactive Security Configuration Checker (/tools/security-checker.html).
   100% client-side: answers are saved in this browser's localStorage only. */
(function () {
  "use strict";
  var T = window.TRP4, $ = T.$;
  var root = $("sc-app");
  if (!root) return;
  var KEY = "tr-security-checker-v1";
  var STATUSES = [["pass", "Pass"], ["progress", "In progress"], ["gap", "Gap"], ["na", "N/A"]];
  var WEIGHT = { critical: 3, high: 2, medium: 1 };
  var controls = Array.prototype.slice.call(root.querySelectorAll("[data-sc-control]"));
  var state = T.store(KEY) || {};

  function statusOf(c) { var s = state[c.getAttribute("data-sc-control")]; return s && /^(pass|progress|gap|na)$/.test(s) ? s : ""; }

  function pct(n, d) { return d ? Math.round((n / d) * 100) : 0; }

  function render() {
    var totW = 0, gotW = 0, counts = { pass: 0, progress: 0, gap: 0, na: 0, open: 0 };
    var domains = {};
    controls.forEach(function (c) {
      var s = statusOf(c), pr = c.getAttribute("data-sc-priority"), dom = c.getAttribute("data-sc-domain");
      domains[dom] = domains[dom] || { w: 0, got: 0, pass: 0, total: 0, gap: 0 };
      c.setAttribute("data-sc-status", s || "open");
      c.querySelectorAll("[data-sc-set]").forEach(function (b) {
        b.setAttribute("aria-pressed", b.getAttribute("data-sc-set") === s ? "true" : "false");
      });
      if (s === "na") { counts.na++; return; }
      var w = WEIGHT[pr] || 1;
      totW += w; domains[dom].w += w; domains[dom].total++;
      if (s === "pass") { gotW += w; domains[dom].got += w; counts.pass++; domains[dom].pass++; }
      else if (s === "progress") { gotW += w / 2; domains[dom].got += w / 2; counts.progress++; }
      else if (s === "gap") { counts.gap++; domains[dom].gap++; }
      else counts.open++;
    });
    var score = pct(gotW, totW);
    $("sc-score").textContent = score + "%";
    $("sc-meter").value = score;
    $("sc-meter").textContent = score + "%";
    $("sc-summary").textContent = counts.pass + " pass · " + counts.progress + " in progress · " + counts.gap + " gap · " + counts.na + " N/A · " + counts.open + " not assessed";
    var assessed = controls.length - counts.open;
    $("sc-assessed").textContent = assessed + " of " + controls.length + " controls assessed";
    Object.keys(domains).forEach(function (d) {
      var p = pct(domains[d].got, domains[d].w);
      var bar = $("sc-bar-" + d), txt = $("sc-dom-" + d);
      if (bar) { bar.value = p; bar.textContent = p + "%"; }
      if (txt) txt.textContent = p + "% · " + domains[d].pass + "/" + domains[d].total + " pass" + (domains[d].gap ? " · " + domains[d].gap + " gap" : "");
    });
    var gaps = controls.filter(function (c) { var s = statusOf(c); return s === "gap" || s === "progress"; })
      .sort(function (a, b) { return (WEIGHT[b.getAttribute("data-sc-priority")] || 0) - (WEIGHT[a.getAttribute("data-sc-priority")] || 0); });
    var ol = $("sc-actions");
    T.clear(ol);
    if (!gaps.length) ol.appendChild(T.el("li", "fine", "No gaps or in-progress controls recorded yet."));
    gaps.forEach(function (c) {
      var li = T.el("li");
      li.appendChild(T.el("span", "p4-prio p4-prio-" + c.getAttribute("data-sc-priority"), c.getAttribute("data-sc-priority")));
      li.appendChild(document.createTextNode(" " + c.querySelector(".sc-title").textContent + " ("));
      li.appendChild(T.el("span", "", statusOf(c) === "gap" ? "Gap" : "In progress"));
      li.appendChild(document.createTextNode(")"));
      var a = c.querySelector(".sc-link a");
      if (a) { li.appendChild(document.createTextNode(" — ")); var l = T.el("a", "", a.textContent); l.href = a.getAttribute("href"); li.appendChild(l); }
      ol.appendChild(li);
    });
    return { score: score, counts: counts, domains: domains };
  }

  function label(s) { for (var i = 0; i < STATUSES.length; i++) if (STATUSES[i][0] === s) return STATUSES[i][1]; return "Not assessed"; }

  function rows() {
    return controls.map(function (c) {
      var a = c.querySelector(".sc-link a");
      return {
        id: c.getAttribute("data-sc-control"),
        domain: c.closest("[data-sc-domain-section]").querySelector("h2").textContent,
        control: c.querySelector(".sc-title").textContent,
        priority: c.getAttribute("data-sc-priority"),
        status: label(statusOf(c)),
        reference: a ? a.href : ""
      };
    });
  }

  root.addEventListener("click", function (ev) {
    var b = ev.target.closest("[data-sc-set]");
    if (!b) return;
    var c = b.closest("[data-sc-control]"), id = c.getAttribute("data-sc-control"), v = b.getAttribute("data-sc-set");
    if (state[id] === v) delete state[id]; else state[id] = v;
    T.store(KEY, state);
    render();
  });
  $("sc-reset").addEventListener("click", function () {
    state = {}; T.store(KEY, null); render();
    T.setStatus("sc-status", "All answers cleared.", "ok");
  });
  $("sc-md").addEventListener("click", function () {
    var r = render(), out = ["# Microsoft 365 security configuration check", "", "Readiness score: **" + r.score + "%** (Critical = 3, High = 2, Medium = 1; Pass = full weight, In progress = half, N/A excluded)", "", $("sc-summary").textContent, ""];
    var cur = "";
    rows().forEach(function (x) {
      if (x.domain !== cur) { cur = x.domain; out.push("## " + cur, "", "| Control | Priority | Status | Reference |", "|---|---|---|---|"); }
      out.push("| " + x.control.replace(/\|/g, "\\|") + " | " + x.priority + " | " + x.status + " | " + (x.reference ? "[link](" + x.reference + ")" : "") + " |");
    });
    out.push("", "Generated with the Tenant Recipes Security Configuration Checker. Self-assessment, not an audit.");
    T.download("m365-security-configuration-check.md", out.join("\n") + "\n", "text/markdown");
    T.setStatus("sc-status", "Markdown export downloaded.", "ok");
  });
  $("sc-json").addEventListener("click", function () {
    var r = render();
    var doms = {};
    Object.keys(r.domains).forEach(function (d) { doms[d] = { score: pct(r.domains[d].got, r.domains[d].w), pass: r.domains[d].pass, applicable: r.domains[d].total }; });
    var data = { tool: "Tenant Recipes Security Configuration Checker", exported: new Date().toISOString(), readinessScore: r.score, counts: r.counts, domains: doms, controls: rows() };
    T.download("m365-security-configuration-check.json", JSON.stringify(data, null, 2) + "\n", "application/json");
    T.setStatus("sc-status", "JSON export downloaded.", "ok");
  });
  render();
})();
