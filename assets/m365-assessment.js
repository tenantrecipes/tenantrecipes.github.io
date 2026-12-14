/* Tenant Recipes: Microsoft 365 security self-assessment (draft 2026-12-14, prototype).
   Runs entirely in the browser. No network requests, no storage: answers exist only on this page until you close it.
   Questions, weights and links come from the JSON block in the page (generated from data/self_assessment.json). */
(function (root) {
  "use strict";
  var R = (typeof require !== "undefined" && typeof module !== "undefined") ? require("./report-ui.js") : root.TRReport;
  var ANSWERS = ["yes", "no", "unknown"];
  var LABEL = { yes: "Yes", no: "No", unknown: "Not sure" };

  /* answers: { questionId: "yes" | "no" | "unknown" }. A missing answer counts as "unknown" (and is reported as unanswered). */
  function assess(data, answers) {
    answers = answers || {};
    var qs = data.questions, order = {};
    data.areas.forEach(function (a, i) { order[a.id] = i; });
    var areas = data.areas.map(function (a) {
      var mine = qs.filter(function (q) { return q.area === a.id; });
      var max = 0, earned = 0, c = { yes: 0, no: 0, unknown: 0 };
      mine.forEach(function (q) {
        var ans = ANSWERS.indexOf(answers[q.id]) >= 0 ? answers[q.id] : "unknown";
        max += q.w; c[ans]++;
        if (ans === "yes") earned += q.w;
      });
      return { id: a.id, title: a.title, max: max, earned: earned, score: max ? Math.round(100 * earned / max) : 0, counts: c, questions: mine.length };
    });
    var tmax = 0, tearn = 0, answered = 0;
    areas.forEach(function (a) { tmax += a.max; tearn += a.earned; });
    qs.forEach(function (q) { if (ANSWERS.indexOf(answers[q.id]) >= 0) answered++; });
    var score = tmax ? Math.round(100 * tearn / tmax) : 0;
    var actions = [];
    qs.forEach(function (q, idx) {
      var given = ANSWERS.indexOf(answers[q.id]) >= 0 ? answers[q.id] : null, ans = given || "unknown";
      if (ans === "yes") return;
      actions.push({ id: q.id, area: q.area, w: q.w, status: ans, unanswered: !given, q: q.q, why: q.why, fix: q.fix, how: q.how, links: q.links, idx: idx });
    });
    actions.sort(function (x, y) {
      return (y.w - x.w) || ((x.status === "no" ? 0 : 1) - (y.status === "no" ? 0 : 1)) || (order[x.area] - order[y.area]) || (x.idx - y.idx);
    });
    return { score: score, grade: R.grade(score), areas: areas, actions: actions, answered: answered, total: qs.length, counts: { yes: qs.length - actions.length, no: actions.filter(function (a) { return a.status === "no"; }).length, unknown: actions.filter(function (a) { return a.status === "unknown"; }).length } };
  }
  var TIER = { 3: "Do first (high impact)", 2: "Do next (important)", 1: "Then (good practice)" };
  var NEXT = [
    { t: "Check: domain email and Microsoft 365 DNS", u: "tools/security-check/" },
    { t: "Check: website security headers and TLS", u: "tools/website-security-check/" },
    { t: "Tool: Maester (continuous Microsoft 365 security tests)", u: "tools/maester.html" },
    { t: "Tool: ScubaGear (CISA Microsoft 365 baseline assessment)", u: "tools/scubagear.html" }
  ];
  function actionLine(a) {
    return a.status === "no" ? a.fix : "Find out first: " + a.how + " Then: " + a.fix;
  }
  function reportHtml(res, data, now) {
    var e = R.esc, h = "<p class=\"fine\">Tenant Recipes · Microsoft 365 security self-assessment (prototype)</p><h1>Your Microsoft 365 security self-assessment</h1>";
    h += "<p><span class=\"g\">" + e(res.grade) + "</span> &nbsp; Score " + res.score + "/100 · " + res.counts.yes + " yes · " + res.counts.no + " no · " + res.counts.unknown + " not sure</p><p class=\"fine\">Generated " + e((now || new Date()).toISOString()) + ". Based on your own answers: nothing was verified against your tenant.</p>";
    h += "<h2>Score per area</h2><table><tr><th>Area</th><th>Score</th><th>Yes / No / Not sure</th></tr>" + res.areas.map(function (a) { return "<tr><td>" + e(a.title) + "</td><td>" + a.score + "/100</td><td>" + a.counts.yes + " / " + a.counts.no + " / " + a.counts.unknown + "</td></tr>"; }).join("") + "</table>";
    h += "<h2>Your prioritised action list</h2>";
    [3, 2, 1].forEach(function (w) {
      var xs = res.actions.filter(function (a) { return a.w === w; });
      if (!xs.length) return;
      h += "<h3>" + e(TIER[w]) + "</h3>";
      xs.forEach(function (a) {
        h += "<section class=\"" + (a.status === "no" ? "fail" : "warn") + "\"><h3><span class=\"pill\">" + e(LABEL[a.status]) + "</span>" + e(a.q) + "</h3><p><strong>Why it matters:</strong> " + e(a.why) + "</p><p><strong>What to do:</strong> " + e(actionLine(a)) + "</p>";
        h += "<p>" + a.links.map(function (l) { return "<a href=\"" + e(R.absUrl(l.u)) + "\">" + e(l.t) + "</a>"; }).join(" · ") + "</p></section>";
      });
    });
    if (!res.actions.length) h += "<p>Every question was answered Yes. Re-check the answers against your tenant, then keep them current.</p>";
    h += "<h2>How the score works</h2><p>" + e(data.weighting.note) + " Area score = earned weight / possible weight × 100. Grade: A 90+, B 75+, C 60+, D 40+, otherwise F. This is Tenant Recipes' own weighting, not a Microsoft score and not a certification.</p>";
    h += "<p class=\"fine\">Self-assessment from your own answers; Microsoft 365 features and licensing change, so confirm each item in the linked guide and Microsoft documentation. Provided as is, without warranty. https://tenantrecipes.com/tools/m365-self-assessment/</p>";
    return R.pageHtml("Microsoft 365 security self-assessment", h);
  }
  var API = { assess: assess, reportHtml: reportHtml, actionLine: actionLine, TIER: TIER, NEXT: NEXT };
  if (typeof module !== "undefined" && module.exports) { module.exports = API; return; }
  root.TRAssessment = API;

  /* ================= UI ================= */
  var el = R.el;
  var REL = (document.currentScript && document.currentScript.getAttribute("data-rel")) || "../../";
  var data = null, last = null;
  function counter() {
    var n = document.querySelectorAll("#sa-form input[type=radio]:checked").length;
    var c = document.getElementById("sa-count"); if (c) c.textContent = n + " of " + data.questions.length + " answered";
  }
  function collect() {
    var a = {};
    data.questions.forEach(function (q) { var r = document.querySelector("#sa-form input[name=" + q.id + "]:checked"); if (r) a[q.id] = r.value; });
    return a;
  }
  function renderResult(res) {
    var out = document.getElementById("sa-out"); out.textContent = "";
    var sum = el("div", "mdc-sum");
    var g = el("p", "mdc-grade mdc-g-" + res.grade.toLowerCase(), res.grade); g.setAttribute("aria-label", "Grade " + res.grade); sum.appendChild(g);
    var t = el("div"); t.appendChild(el("h2", "", "Your result"));
    t.appendChild(el("p", "", "Score " + res.score + "/100 · " + res.counts.yes + " yes · " + res.counts.no + " no · " + res.counts.unknown + " not sure"));
    t.appendChild(el("p", "fine", (res.answered < res.total ? (res.total - res.answered) + " unanswered question(s) count as Not sure. " : "") + "Based only on your answers; nothing was checked in your tenant. The weights are listed below."));
    sum.appendChild(t); out.appendChild(sum);
    var bar = el("div", "mdc-bar sc-actions");
    var dl = el("button", "btn", "Download report (HTML)"); dl.type = "button";
    var pr = el("button", "btn", "Save as PDF / print"); pr.type = "button";
    dl.addEventListener("click", function () { R.downloadHtml("m365-security-self-assessment.html", reportHtml(last, data)); });
    pr.addEventListener("click", function () { window.print(); });
    bar.appendChild(dl); bar.appendChild(pr); out.appendChild(bar);
    out.appendChild(el("h3", "sc-group", "Score per area"));
    var tbl = el("table", "sa-areas");
    var thead = el("tr"); ["Area", "Score", "Yes / No / Not sure"].forEach(function (x) { thead.appendChild(el("th", "", x)); }); tbl.appendChild(thead);
    res.areas.forEach(function (a) {
      var tr = el("tr"); tr.appendChild(el("td", "", a.title));
      var td = el("td"); var m = el("meter"); m.min = 0; m.max = 100; m.low = 50; m.high = 75; m.optimum = 100; m.value = a.score; m.setAttribute("aria-label", a.title + " score");
      td.appendChild(m); td.appendChild(document.createTextNode(" " + a.score + "/100")); tr.appendChild(td);
      tr.appendChild(el("td", "", a.counts.yes + " / " + a.counts.no + " / " + a.counts.unknown)); tbl.appendChild(tr);
    });
    out.appendChild(tbl);
    out.appendChild(el("h3", "sc-group", "Your prioritised action list"));
    [3, 2, 1].forEach(function (w) {
      var xs = res.actions.filter(function (a) { return a.w === w; });
      if (!xs.length) return;
      out.appendChild(el("h4", "sa-tier", TIER[w]));
      xs.forEach(function (a) {
        var box = el("section", "mdc-c mdc-" + (a.status === "no" ? "fail" : "warn"));
        var h = el("h4"); h.appendChild(el("span", "mdc-pill", LABEL[a.status])); h.appendChild(document.createTextNode(" " + a.q)); box.appendChild(h);
        var why = el("p"); why.appendChild(el("strong", "", "Why it matters: ")); why.appendChild(document.createTextNode(a.why)); box.appendChild(why);
        var fx = el("p", "sc-fix"); fx.appendChild(el("strong", "", "What to do: ")); fx.appendChild(document.createTextNode(actionLine(a))); box.appendChild(fx);
        var p = el("p", "mdc-links"); a.links.forEach(function (l, i) { if (i) p.appendChild(document.createTextNode(" · ")); p.appendChild(R.linkEl(l, REL)); }); box.appendChild(p);
        out.appendChild(box);
      });
    });
    if (!res.actions.length) out.appendChild(el("p", "", "Every question was answered Yes. Re-check the answers against your tenant, then keep them current."));
    var nx = el("section", "sc-next"); nx.appendChild(el("h3", "", "Where to go next"));
    var ul = el("ul"); NEXT.forEach(function (l) { var li = el("li"); li.appendChild(R.linkEl(l, REL)); ul.appendChild(li); }); nx.appendChild(ul); out.appendChild(nx);
    out.focus();
  }
  function init() {
    var form = document.getElementById("sa-form"), node = document.getElementById("sa-data"); if (!form || !node) return;
    data = JSON.parse(node.textContent);
    form.addEventListener("change", counter);
    form.addEventListener("submit", function (ev) { ev.preventDefault(); last = assess(data, collect()); renderResult(last); });
    var rs = document.getElementById("sa-reset");
    if (rs) rs.addEventListener("click", function () { form.reset(); document.getElementById("sa-out").textContent = ""; last = null; counter(); });
    counter();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})(typeof window !== "undefined" ? window : globalThis);
