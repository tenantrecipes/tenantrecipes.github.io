/* Tenant Recipes: AI Tool Risk Triage & Approval Template (draft 2026-12-28).
   Vendor-neutral. Runs 100% in the browser: no network requests, no storage. Answers exist only on this page. */
(function () {
  "use strict";

  var REQUIRED = ["data", "account", "signin", "residency", "transparency", "access", "use", "review", "scope", "alternative"];
  var STEP_OF = { data: 1, account: 2, signin: 2, residency: 2, transparency: 2, access: 2, use: 3, review: 3, scope: 3, alternative: 3 };

  var L = {
    data: { public: "Public or non-sensitive", internal: "Internal business documents", personal: "Personal data / HR / GDPR-regulated",
            confidential: "Confidential IP, financials, customer contracts or source code", regulated: "Regulated or critical-infrastructure data" },
    account: { enterprise: "Enterprise/business plan with DPA and no training on our data by default", "paid-unclear": "Paid plan, agreement or training terms unclear",
               consumer: "Consumer, free or personal account", unknown: "Not sure" },
    signin: { "sso-audit": "SSO (Entra ID or other IdP) with audit logs", sso: "SSO without usable audit logs", personal: "Personal or shared login", unknown: "Not sure" },
    residency: { approved: "EU/EEA or approved region", other: "Region not approved", unknown: "Not sure" },
    transparency: { good: "Subprocessors listed, SOC 2 / ISO 27001 or equivalent available", partial: "Some transparency, gaps remain", poor: "Little or no transparency", unknown: "Not sure" },
    access: { standalone: "Standalone (copy-paste or upload)", connectors: "API or connectors to Microsoft 365, Drive, CRM or similar", unknown: "Not sure" },
    use: { individual: "Individual productivity and drafting", team: "Team-wide use", automated: "Automated decisions or customer-facing output" },
    review: { yes: "Human review before use", no: "No human review before use", unknown: "Not sure" },
    scope: { pilot: "One person or small named pilot", department: "Department or several teams", org: "Organisation-wide" },
    alternative: { yes: "Yes", no: "No", unknown: "Not sure" }
  };

  var DECISION = {
    low: { badge: "Approve (Low risk)", short: "Approve" },
    medium: { badge: "Approve with guardrails (Medium risk)", short: "Approve with guardrails" },
    high: { badge: "Hold / Block & offer approved alternative (High risk)", short: "Hold / Block" }
  };

  function sensitive(d) { return d === "personal" || d === "confidential" || d === "regulated"; }

  function triage(a) {
    var drivers = [], hard = [];
    var d = a.data;
    if (d === "regulated") hard.push("Regulated or critical-infrastructure data needs a formal review before any AI tool processes it.");
    if ((d === "personal" || d === "confidential") && a.account === "consumer") hard.push("Personal or confidential data in a consumer, free or personal account: training, retention and contract terms are not controlled.");
    if (sensitive(d) && a.signin === "personal") hard.push("Sensitive data with a personal or shared login: no organisational identity, access control or audit trail.");
    if (a.use === "automated" && a.review !== "yes") hard.push("Automated decisions or customer-facing output without confirmed human review.");
    if (a.use === "automated" && sensitive(d)) hard.push("Automated decisions or customer-facing output involving sensitive data.");
    var strongVendor = a.account === "enterprise" && a.signin === "sso-audit" && a.residency === "approved";
    if (a.access === "connectors" && (d === "confidential" || d === "regulated") && !strongVendor) hard.push("Connectors to company systems can expose confidential or regulated data at scale, and the vendor setup is not fully controlled.");

    if (d === "personal") drivers.push("Personal data is involved: GDPR obligations such as a lawful basis, a data processing agreement and possibly a DPIA apply.");
    if (d === "confidential") drivers.push("Confidential IP, financials, contracts or source code could leak or be retained by the vendor.");
    if (d === "internal") drivers.push("Internal business documents are not public and should stay in controlled business accounts.");
    if (a.account === "consumer") drivers.push("Consumer, free or personal account: prompts may be used for training and there is usually no business agreement.");
    if (a.account === "paid-unclear") drivers.push("The agreement or training terms are unclear.");
    if (a.account === "unknown") drivers.push("The account type and contract terms are not known.");
    if (a.signin === "personal") drivers.push("Personal or shared login: leavers keep access and activity cannot be attributed.");
    if (a.signin === "sso") drivers.push("Single sign-on is used, but audit logs are not available.");
    if (a.signin === "unknown") drivers.push("Sign-in and audit setup is not known.");
    if (a.residency === "other") drivers.push("Data is processed in a region that is not approved.");
    if (a.residency === "unknown") drivers.push("Data residency is not known.");
    if (a.transparency === "partial") drivers.push("Vendor transparency has gaps (subprocessors or assurance reports).");
    if (a.transparency === "poor") drivers.push("Little or no vendor transparency about subprocessors and security assurance.");
    if (a.transparency === "unknown") drivers.push("Vendor transparency is not known.");
    if (a.access === "connectors") drivers.push("Connectors or APIs can reach more company data than users paste by hand.");
    if (a.access === "unknown") drivers.push("It is not known whether the tool connects to company systems.");
    if (a.use === "team") drivers.push("Team-wide use spreads prompts, shared assistants or agents across more people and data.");
    if (a.use === "automated" && hard.indexOf("Automated decisions or customer-facing output without confirmed human review.") < 0 && !sensitive(d)) drivers.push("Automated or customer-facing output can reach people without a person checking it.");
    if (a.review === "no" && a.use !== "automated") drivers.push("Output is used without human review.");
    if (a.review === "unknown") drivers.push("It is not known whether a person reviews the output.");
    if (a.scope === "department") drivers.push("Rollout covers a department or several teams.");
    if (a.scope === "org") drivers.push("Organisation-wide rollout.");

    var low = (d === "public" || d === "internal") && a.account === "enterprise" && a.signin === "sso-audit" && a.residency === "approved"
      && (a.transparency === "good" || d === "public") && a.use === "individual" && (a.review === "yes" || d === "public")
      && a.scope === "pilot" && (a.access === "standalone" || d === "public");

    var level = hard.length ? "high" : (low ? "low" : "medium");
    var top = hard.concat(drivers.filter(function (x) { return hard.indexOf(x) < 0; }));
    if (!top.length) top.push("No significant risk drivers: low-sensitivity data in a controlled business setup with limited scope.");
    return { level: level, drivers: top.slice(0, 6), guardrails: guardrails(a, level) };
  }

  function guardrails(a, level) {
    var g = [], d = a.data;
    if (level === "high") {
      g.push(a.alternative === "yes" ? "Do not approve this tool for this use. Direct the requester to the already approved alternative."
        : "Do not approve this tool for this use. Offer or identify an approved enterprise AI tool instead.");
      g.push("Block consumer or free accounts for company data where technically possible.");
      g.push("If the business still needs this tool: security and privacy review, signed agreement with no training, approved data residency, and a DPIA where personal data is involved.");
      if (a.access === "connectors") g.push("Do not enable connectors or API access to company systems until the tool is approved.");
      g.push("Reassess within 3 months or when the vendor setup changes.");
      return g;
    }
    if (a.account !== "enterprise") g.push("Use only a business or enterprise plan with a signed data processing agreement and no training on our data; confirm this in writing.");
    else g.push("Keep the business plan with the data processing agreement and no-training terms; re-check them at renewal.");
    if (a.signin !== "sso-audit") g.push("Require single sign-on through Entra ID (or your identity provider) and enable audit logs; no personal or shared logins.");
    else g.push("Keep single sign-on and audit logging enabled; review access when people join or leave.");
    if (a.residency !== "approved") g.push("Confirm where data is processed and stored, and use an EU/EEA or otherwise approved region.");
    if (a.transparency !== "good") g.push("Ask the vendor for its subprocessor list and SOC 2, ISO/IEC 27001 or equivalent assurance before wider use.");
    if (sensitive(d)) g.push("Limit personal or confidential data to what is strictly needed; apply sensitivity labels and DLP (for example Microsoft Purview) where available.");
    else g.push("Do not enter personal, confidential or regulated data unless this triage is repeated for that data.");
    if (a.access === "connectors") g.push("Approve connectors individually, grant least-privilege permissions and review what data they can reach.");
    if (a.review !== "yes" || a.use === "automated") g.push("Require a person to review AI output before it is used, sent or acted on.");
    if (level === "medium" && (a.scope !== "pilot" || a.use === "team")) g.push("Start with a small named pilot group before a department or organisation-wide rollout.");
    if (a.alternative === "yes" && level === "medium") g.push("Check whether the already approved alternative meets the need before adding another tool.");
    g.push("Record the tool and decision in the approved AI tools inventory and review it on the next review date.");
    return g;
  }

  function addMonths(iso, m) {
    var p = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || "");
    var dt = p ? new Date(Date.UTC(+p[1], +p[2] - 1, +p[3])) : new Date();
    var day = dt.getUTCDate();
    dt.setUTCDate(1);
    dt.setUTCMonth(dt.getUTCMonth() + m);
    var last = new Date(Date.UTC(dt.getUTCFullYear(), dt.getUTCMonth() + 1, 0)).getUTCDate();
    dt.setUTCDate(Math.min(day, last));
    return dt.toISOString().slice(0, 10);
  }

  function todayIso() {
    var n = new Date();
    return n.getFullYear() + "-" + String(n.getMonth() + 1).padStart(2, "0") + "-" + String(n.getDate()).padStart(2, "0");
  }

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  function collect(form) {
    var a = {}, missing = [];
    REQUIRED.forEach(function (n) {
      var c = form.querySelector('input[name="' + n + '"]:checked');
      if (c) a[n] = c.value; else missing.push(n);
    });
    a.tool = (form.elements.tool.value || "").trim().slice(0, 120);
    a.requester = (form.elements.requester.value || "").trim().slice(0, 120);
    a.date = form.elements.date.value || todayIso();
    return { a: a, missing: missing };
  }

  function record(a, r) {
    var months = r.level === "low" ? 12 : r.level === "medium" ? 6 : 3;
    var next = addMonths(a.date, months);
    var rows = [
      ["Tool", a.tool || "(not specified)"],
      ["Department / requester", a.requester || "(not specified)"],
      ["Review date", a.date],
      ["Data classification", L.data[a.data]],
      ["Vendor controls", "Account: " + L.account[a.account] + ". Sign-in: " + L.signin[a.signin] + ". Residency: " + L.residency[a.residency]
        + ". Transparency: " + L.transparency[a.transparency] + ". Access: " + L.access[a.access] + "."],
      ["Usage", L.use[a.use] + ". " + L.review[a.review] + ". Scope: " + L.scope[a.scope] + ". Approved alternative exists: " + L.alternative[a.alternative] + "."],
      ["Decision", DECISION[r.level].badge],
      ["Mandatory guardrails", r.guardrails],
      ["Next review date", next + (r.level === "high" ? " (reassessment before any use)" : "")]
    ];
    return { rows: rows, next: next };
  }

  function recordText(a, r, rec) {
    var lines = ["AI tool approval / decision record", ""];
    rec.rows.forEach(function (row) {
      if (Array.isArray(row[1])) {
        lines.push(row[0] + ":");
        row[1].forEach(function (g, i) { lines.push("  " + (i + 1) + ". " + g); });
      } else lines.push(row[0] + ": " + row[1]);
    });
    lines.push("Top risk drivers:");
    r.drivers.forEach(function (x, i) { lines.push("  " + (i + 1) + ". " + x); });
    lines.push("", "Sign-off, IT / Security: ____________________  Date: ____________",
      "Sign-off, Business owner: ____________________  Date: ____________", "",
      "Triage aid generated locally with the Tenant Recipes AI Tool Risk Triage. Not a legal assessment.");
    return lines.join("\n");
  }

  var lastText = "";

  function render(a, r) {
    var out = document.getElementById("sa-out");
    out.textContent = "";
    var rec = record(a, r);
    lastText = recordText(a, r, rec);

    var sum = el("section", "atr-result atr-" + r.level);
    sum.setAttribute("aria-labelledby", "atr-res-h");
    sum.appendChild(el("p", "atr-k", "Recommendation"));
    var h = el("h2", "", "Triage result"); h.id = "atr-res-h"; sum.appendChild(h);
    sum.appendChild(el("p", "atr-badge atr-badge-" + r.level, DECISION[r.level].badge));
    if (a.tool) sum.appendChild(el("p", "atr-tool", "Tool: " + a.tool));
    sum.appendChild(el("h3", "", "Top risk drivers"));
    var ul = el("ul");
    r.drivers.forEach(function (x) { ul.appendChild(el("li", "", x)); });
    sum.appendChild(ul);
    sum.appendChild(el("h3", "", r.level === "low" ? "Conditions to keep" : (r.level === "high" ? "Required before any use" : "Required guardrails")));
    var gl = el("ul");
    r.guardrails.forEach(function (x) { gl.appendChild(el("li", "", x)); });
    sum.appendChild(gl);
    out.appendChild(sum);

    var box = el("section", "atr-record");
    box.setAttribute("aria-labelledby", "atr-rec-h");
    var h2 = el("h2", "", "Approval / decision record"); h2.id = "atr-rec-h"; box.appendChild(h2);
    var dl = el("dl", "atr-dl");
    rec.rows.forEach(function (row) {
      dl.appendChild(el("dt", "", row[0]));
      var dd = el("dd");
      if (Array.isArray(row[1])) {
        var ol = el("ol");
        row[1].forEach(function (g) { ol.appendChild(el("li", "", g)); });
        dd.appendChild(ol);
      } else if (row[0] === "Decision") {
        dd.appendChild(el("span", "atr-badge atr-badge-sm atr-badge-" + r.level, row[1]));
      } else dd.textContent = row[1];
      dl.appendChild(dd);
    });
    box.appendChild(dl);
    var sig = el("div", "atr-sign");
    ["IT / Security", "Business owner"].forEach(function (who) {
      var s = el("div", "atr-sign-b");
      s.appendChild(el("p", "atr-sign-w", "Sign-off, " + who));
      s.appendChild(el("p", "atr-sign-l", "Name and signature:"));
      s.appendChild(el("p", "atr-sign-l", "Date:"));
      sig.appendChild(s);
    });
    box.appendChild(sig);
    box.appendChild(el("p", "fine", "Triage aid generated locally in your browser. Not a legal assessment or certification."));

    var bar = el("div", "mdc-bar atr-actions");
    var copy = el("button", "btn p", "Copy summary"); copy.type = "button"; copy.id = "atr-copy";
    var pdf = el("button", "btn", "Download as PDF"); pdf.type = "button"; pdf.id = "atr-pdf";
    var st = el("span", "fine", ""); st.id = "atr-copy-status"; st.setAttribute("role", "status"); st.setAttribute("aria-live", "polite");
    bar.appendChild(copy); bar.appendChild(pdf); bar.appendChild(st);
    box.appendChild(bar);
    out.appendChild(box);

    copy.addEventListener("click", function () {
      function ok() { st.textContent = "Copied the decision record to the clipboard."; copy.setAttribute("data-copied", "true"); }
      function fallback() {
        var ta = document.createElement("textarea");
        ta.value = lastText; ta.setAttribute("readonly", ""); ta.className = "atr-clip";
        document.body.appendChild(ta); ta.select();
        var done = false;
        try { done = document.execCommand("copy"); } catch (e) { done = false; }
        document.body.removeChild(ta);
        if (done) ok(); else st.textContent = "Copy failed. Select the record text and copy it manually.";
      }
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(lastText).then(ok, fallback);
      else fallback();
    });
    pdf.addEventListener("click", function () {
      var shared = document.getElementById("tr-pdf-btn");
      if (shared) shared.click(); else window.print();
    });
    out.focus();
  }

  function updateCount(form) {
    var n = REQUIRED.filter(function (k) { return form.querySelector('input[name="' + k + '"]:checked'); }).length;
    var c = document.getElementById("atr-count");
    if (c) c.textContent = n + " of " + REQUIRED.length + " questions answered";
  }

  function init() {
    var form = document.getElementById("sa-form");
    if (!form) return;
    var date = document.getElementById("atr-date");
    if (date && !date.value) date.value = todayIso();
    form.addEventListener("change", function () { updateCount(form); });
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var res = collect(form), err = document.getElementById("atr-err");
      document.querySelectorAll(".atr-missing").forEach(function (x) { x.classList.remove("atr-missing"); });
      if (res.missing.length) {
        var steps = [];
        res.missing.forEach(function (n) {
          if (steps.indexOf(STEP_OF[n]) < 0) steps.push(STEP_OF[n]);
          var w = n === "data" ? document.getElementById("atr-data-wrap") : document.getElementById("atr-" + n + "-wrap");
          if (w) w.classList.add("atr-missing");
        });
        err.textContent = "Please answer all questions before generating the triage. Missing answers in step " + steps.join(", step ") + ".";
        err.hidden = false;
        var first = form.querySelector(".atr-missing input");
        if (first) first.focus();
        return;
      }
      err.hidden = true; err.textContent = "";
      render(res.a, triage(res.a));
    });
    var rst = document.getElementById("atr-reset");
    if (rst) rst.addEventListener("click", function () {
      form.reset();
      if (date) date.value = todayIso();
      document.getElementById("sa-out").textContent = "";
      var err = document.getElementById("atr-err"); err.hidden = true;
      document.querySelectorAll(".atr-missing").forEach(function (x) { x.classList.remove("atr-missing"); });
      lastText = "";
      updateCount(form);
    });
    updateCount(form);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
