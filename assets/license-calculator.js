/* UX Pack 4: Microsoft 365 License & Capability Calculator (/tools/license-calculator.html).
   100% client-side. Prices are editable estimates typed by the visitor, not Microsoft quotes. */
(function () {
  "use strict";
  var T = window.TRP4, $ = T.$;
  var table = $("lc-plans");
  if (!table) return;
  var KEY = "tr-license-calculator-v1";
  var rows = Array.prototype.slice.call(table.querySelectorAll("[data-lc-plan]"));

  function num(v) { var n = parseFloat(String(v).replace(",", ".")); return isFinite(n) && n >= 0 ? n : 0; }
  function money(n, cur) {
    var s;
    try { s = new Intl.NumberFormat(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(n); }
    catch (e) { s = n.toFixed(2); }
    return cur ? s + " " + cur : s;
  }

  function calc() {
    var cur = $("lc-currency").value.trim().slice(0, 8);
    var monthly = 0, seats = 0;
    var lines = [];
    rows.forEach(function (tr) {
      var id = tr.getAttribute("data-lc-plan");
      var s = Math.floor(num(tr.querySelector("[data-lc-seats]").value));
      var p = num(tr.querySelector("[data-lc-price]").value);
      var m = s * p;
      tr.querySelector("[data-lc-monthly]").textContent = money(m, cur);
      tr.querySelector("[data-lc-annual]").textContent = money(m * 12, cur);
      monthly += m; seats += s;
      if (s) lines.push({ plan: id, name: tr.querySelector("[data-lc-name]").textContent, seats: s, pricePerSeatMonth: p, monthly: m, annual: m * 12 });
    });
    $("lc-total-seats").textContent = String(seats);
    $("lc-total-monthly").textContent = money(monthly, cur);
    $("lc-total-annual").textContent = money(monthly * 12, cur);
    save();
    return { currency: cur, lines: lines, seats: seats, monthly: monthly, annual: monthly * 12 };
  }

  function save() {
    var d = { currency: $("lc-currency").value, plans: {} };
    rows.forEach(function (tr) {
      d.plans[tr.getAttribute("data-lc-plan")] = [tr.querySelector("[data-lc-seats]").value, tr.querySelector("[data-lc-price]").value];
    });
    T.store(KEY, d);
  }
  function restore() {
    var d = T.store(KEY);
    if (!d) return;
    if (typeof d.currency === "string") $("lc-currency").value = d.currency;
    rows.forEach(function (tr) {
      var v = d.plans && d.plans[tr.getAttribute("data-lc-plan")];
      if (v) { tr.querySelector("[data-lc-seats]").value = v[0]; tr.querySelector("[data-lc-price]").value = v[1]; }
    });
  }

  table.addEventListener("input", calc);
  $("lc-currency").addEventListener("input", calc);
  $("lc-reset").addEventListener("click", function () {
    rows.forEach(function (tr) { tr.querySelector("[data-lc-seats]").value = "0"; tr.querySelector("[data-lc-price]").value = ""; });
    T.store(KEY, null); calc();
    T.setStatus("lc-status", "Calculator reset.", "ok");
  });
  $("lc-csv").addEventListener("click", function () {
    var r = calc();
    var q = function (s) { return '"' + String(s).replace(/"/g, '""') + '"'; };
    var out = ["Plan,Seats,Estimated price per seat per month,Monthly estimate,Annual estimate,Currency"];
    r.lines.forEach(function (l) { out.push([q(l.name), l.seats, l.pricePerSeatMonth, l.monthly.toFixed(2), l.annual.toFixed(2), q(r.currency)].join(",")); });
    out.push([q("Total"), r.seats, "", r.monthly.toFixed(2), r.annual.toFixed(2), q(r.currency)].join(","));
    out.push("");
    out.push(q("Prices are estimates entered by the user, not Microsoft quotes."));
    T.download("m365-license-estimate.csv", out.join("\n") + "\n", "text/csv");
    T.setStatus("lc-status", "CSV downloaded.", "ok");
  });

  /* Capability matrix: highlight selected columns */
  var matrix = $("lc-matrix");
  function highlight() {
    if (!matrix) return;
    var sel = Array.prototype.slice.call(document.querySelectorAll("[data-lc-col]")).filter(function (c) { return c.checked; }).map(function (c) { return c.getAttribute("data-lc-col"); });
    matrix.querySelectorAll("[data-col]").forEach(function (cell) {
      cell.classList.toggle("lc-hl", sel.indexOf(cell.getAttribute("data-col")) >= 0);
    });
  }
  document.querySelectorAll("[data-lc-col]").forEach(function (c) { c.addEventListener("change", highlight); });
  restore();
  calc();
  highlight();
})();
