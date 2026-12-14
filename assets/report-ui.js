/* Tenant Recipes: shared report UI for the interactive checks (draft 2026-12-14). Used by website-check.js and m365-assessment.js.
   Renders a graded report (summary, status per item, explanation, action, guide link), builds a standalone HTML download
   and drives the optional "Email me this report" form. Nothing here talks to the network except initMail (only when the e-mail flag is on). */
(function (root) {
  "use strict";
  var LABEL = { ok: "Pass", warn: "Improve", fail: "Fail", info: "Info" };
  function esc(s) { return String(s).replace(/[&<>"']/g, function (ch) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]; }); }
  function grade(score) { return score >= 90 ? "A" : score >= 75 ? "B" : score >= 60 ? "C" : score >= 40 ? "D" : "F"; }
  function isExt(u) { return /^https?:/.test(u); }
  function absUrl(u) { return isExt(u) ? u : "https://tenantrecipes.com/" + u; }
  var CSS = "body{font:15px/1.5 system-ui,sans-serif;max-width:860px;margin:24px auto;padding:0 16px;color:#1b2233}h1{margin-bottom:4px}.g{display:inline-block;padding:6px 14px;border-radius:10px;background:#1b2233;color:#fff;font-weight:800;font-size:1.6rem}section{border:1px solid #d9deea;border-left:4px solid #9aa4bd;border-radius:8px;padding:10px 14px;margin:10px 0}section.ok{border-left-color:#1f8a4c}section.warn{border-left-color:#c98a00}section.fail{border-left-color:#c8322b}.pill{font-size:.72rem;font-weight:700;text-transform:uppercase;margin-right:6px}pre{background:#0b1224;color:#dfe6ff;padding:8px 10px;border-radius:6px;white-space:pre-wrap;word-break:break-all;font-size:.82rem}.fine{color:#555;font-size:.85rem}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #e3e7f0;padding:6px 8px;text-align:left}";

  /* checks: [{status,title,summary,details[],records[],fix,links[{t,u}],group,weight,score}] */
  function checksHtml(checks, groups) {
    var h = "";
    groups.forEach(function (grp) {
      var cs = checks.filter(function (c) { return c.group === grp[0]; });
      if (!cs.length) return;
      h += "<h2>" + esc(grp[1]) + "</h2>";
      cs.forEach(function (c) {
        h += "<section class=\"" + c.status + "\"><h3><span class=\"pill\">" + LABEL[c.status] + "</span>" + esc(c.title) + "</h3><p>" + esc(c.summary) + "</p>";
        if (c.details && c.details.length) h += "<ul>" + c.details.map(function (x) { return "<li>" + esc(x) + "</li>"; }).join("") + "</ul>";
        if (c.records && c.records.length) h += "<pre>" + esc(c.records.join("\n")) + "</pre>";
        if (c.fix && (c.status === "warn" || c.status === "fail")) h += "<p><strong>What to do:</strong> " + esc(c.fix) + "</p>";
        if (c.links && c.links.length) h += "<p>" + c.links.map(function (l) { return "<a href=\"" + esc(absUrl(l.u)) + "\">" + esc(l.t) + "</a>"; }).join(" · ") + "</p>";
        h += "</section>";
      });
    });
    return h;
  }
  function pageHtml(title, bodyHtml) {
    return "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>" + esc(title) + "</title><style>" + CSS + "</style></head><body>" + bodyHtml + "</body></html>";
  }
  function summaryLine(rep) {
    return "Score " + rep.score + "/100 · " + rep.counts.ok + " pass · " + rep.counts.warn + " improve · " + rep.counts.fail + " fail · " + rep.counts.info + " info";
  }
  function reportHtml(rep, opts) {
    var b = "<p class=\"fine\">Tenant Recipes · " + esc(opts.kicker) + "</p><h1>" + esc(rep.heading) + "</h1><p><span class=\"g\">" + esc(rep.grade) + "</span> &nbsp; " + esc(summaryLine(rep)) + "</p><p class=\"fine\">Generated " + esc(rep.generated) + "</p>";
    b += checksHtml(rep.checks, opts.groups);
    if (opts.next && opts.next.length) b += "<h2>Where to go next</h2><ul>" + opts.next.map(function (l) { return "<li><a href=\"" + esc(absUrl(l.u)) + "\">" + esc(l.t) + "</a></li>"; }).join("") + "</ul>";
    b += "<p class=\"fine\">" + esc(opts.disclaimer) + " Provided as is, without warranty. https://tenantrecipes.com/</p>";
    return pageHtml(opts.kicker + ": " + rep.heading, b);
  }

  var API = { LABEL: LABEL, esc: esc, grade: grade, absUrl: absUrl, CSS: CSS, checksHtml: checksHtml, pageHtml: pageHtml, reportHtml: reportHtml, summaryLine: summaryLine };
  if (typeof module !== "undefined" && module.exports) { module.exports = API; return; }
  root.TRReport = API;

  /* ================= browser only ================= */
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; }
  API.el = el;
  function linkEl(l, rel) { var a = el("a", "", l.t); a.href = isExt(l.u) ? l.u : rel + l.u; if (isExt(l.u)) a.rel = "noopener"; return a; }
  API.linkEl = linkEl;
  function downloadHtml(filename, html) {
    var blob = new Blob([html], { type: "text/html;charset=utf-8" });
    var a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = filename;
    document.body.appendChild(a); a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  }
  API.downloadHtml = downloadHtml;

  /* graded checks list (website check) */
  API.renderChecks = function (out, rep, opts, rel) {
    var sum = el("div", "mdc-sum");
    var g = el("p", "mdc-grade mdc-g-" + rep.grade.toLowerCase(), rep.grade); g.setAttribute("aria-label", "Grade " + rep.grade);
    sum.appendChild(g);
    var t = el("div");
    t.appendChild(el("h2", "", rep.heading));
    t.appendChild(el("p", "", summaryLine(rep)));
    t.appendChild(el("p", "fine", "Generated " + rep.generated.replace("T", " ").slice(0, 16) + " UTC. " + opts.scoreNote));
    sum.appendChild(t); out.appendChild(sum);
    opts.groups.forEach(function (grp) {
      var cs = rep.checks.filter(function (c) { return c.group === grp[0]; });
      if (!cs.length) return;
      out.appendChild(el("h3", "sc-group", grp[1]));
      cs.forEach(function (c) {
        var box = el("section", "mdc-c mdc-" + c.status);
        var h = el("h4"); h.appendChild(el("span", "mdc-pill", LABEL[c.status])); h.appendChild(document.createTextNode(" " + c.title));
        if (c.weight && c.score !== null) h.appendChild(el("span", "sc-pts", Math.round(c.weight * c.score) + "/" + c.weight + " pts"));
        box.appendChild(h); box.appendChild(el("p", "", c.summary));
        if (c.details && c.details.length) { var ul = el("ul"); c.details.forEach(function (x) { ul.appendChild(el("li", "", x)); }); box.appendChild(ul); }
        if (c.records && c.records.length) box.appendChild(el("pre", "mdc-rec", c.records.join("\n")));
        if (c.fix && (c.status === "warn" || c.status === "fail")) { var f = el("p", "sc-fix"); f.appendChild(el("strong", "", "What to do: ")); f.appendChild(document.createTextNode(c.fix)); box.appendChild(f); }
        if (c.links && c.links.length) { var p = el("p", "mdc-links"); c.links.forEach(function (l, i) { if (i) p.appendChild(document.createTextNode(" · ")); p.appendChild(linkEl(l, rel)); }); box.appendChild(p); }
        out.appendChild(box);
      });
    });
  };

  /* optional e-mail request form; the page decides whether it exists (feature flag). cfg: {endpoint, sitekey, getReport(), payload(rep)} */
  API.initMail = function (cfg) {
    var form = document.getElementById("sc-mail-form"); if (!form) return;
    var status = document.getElementById("sc-mail-status"), widget = null;
    if (cfg.endpoint) window.fetch(cfg.endpoint.replace(/\/$/, "") + "/api/report-status", { credentials: "omit", referrerPolicy: "no-referrer" })
      .then(function (r) { return r.json(); }).then(function (j) { var n = document.getElementById("sc-stub"); if (n && j && j.stub === true) n.hidden = false; }).catch(function () {});
    function loadTurnstile() {
      if (!cfg.sitekey || widget !== null) return;
      var s = document.createElement("script"); s.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit"; s.async = true;
      s.onload = function () { widget = window.turnstile.render("#sc-turnstile", { sitekey: cfg.sitekey, action: "report" }); };
      document.head.appendChild(s);
    }
    document.getElementById("sc-mail").addEventListener("focusin", loadTurnstile, { once: true });
    document.getElementById("sc-mail").addEventListener("pointerdown", loadTurnstile, { once: true });
    document.addEventListener("click", function (ev) { if (ev.target && ev.target.closest && ev.target.closest(".sc-actions .btn.p")) loadTurnstile(); });
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var rep = cfg.getReport();
      if (!rep) { status.textContent = "Run a check first."; return; }
      var email = document.getElementById("sc-email").value.trim();
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) { status.textContent = "Enter a valid email address."; return; }
      var body = { email: email, newsletter: document.getElementById("sc-newsletter").checked === true, report: cfg.payload(rep),
        website: form.elements.website ? form.elements.website.value : "",
        turnstile: (window.turnstile && widget !== null) ? window.turnstile.getResponse(widget) : "" };
      if (!cfg.endpoint) { status.textContent = "Prototype: the email service is not connected, so nothing was sent."; return; }
      status.textContent = "Sending request…";
      fetch(cfg.endpoint.replace(/\/$/, "") + "/api/report-request", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body), credentials: "omit", referrerPolicy: "no-referrer" })
        .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
        .then(function (x) {
          if (x.ok && x.j.ok) status.textContent = (x.j.stub ? "Prototype (stub): the request passed all checks, but no email is sent yet. " : "Check your inbox: ") + (x.j.message || "Confirm via the link in the email to receive the report.");
          else status.textContent = "The request could not be processed (" + (x.j.error || "error") + ").";
          if (x.ok && x.j.ok && x.j.confirmUrl && /^http:\/\/(localhost|127\.0\.0\.1)[:/]/.test(x.j.confirmUrl)) {
            var a = el("a", "", " Open the local confirmation link (preview only)"); a.href = x.j.confirmUrl; a.target = "_blank"; a.rel = "noopener"; status.appendChild(a);
          }
          if (window.turnstile && widget !== null) window.turnstile.reset(widget);
        })
        .catch(function () { status.textContent = "The email service could not be reached."; });
    });
  };
})(typeof window !== "undefined" ? window : globalThis);
