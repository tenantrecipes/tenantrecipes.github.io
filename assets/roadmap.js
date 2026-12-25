/* UX Pack 4: Microsoft Roadmap & Deadlines Tracker (/roadmap/). Filters run in the browser.
   Time windows are computed from the visitor's local date, so the page stays correct between builds. */
(function () {
  "use strict";
  var root = document.querySelector("[data-rm]");
  if (!root) return;
  var items = Array.prototype.slice.call(root.querySelectorAll("[data-rm-item]"));
  var groups = Array.prototype.slice.call(root.querySelectorAll("[data-rm-group]"));
  var q = document.getElementById("rm-q"), prod = document.getElementById("rm-product"), win = document.getElementById("rm-window"), kind = document.getElementById("rm-kind");
  var count = document.getElementById("rm-count");

  function today() { var d = new Date(); return d.getFullYear() + "-" + ("0" + (d.getMonth() + 1)).slice(-2) + "-" + ("0" + d.getDate()).slice(-2); }
  function quarterEnd(t) {
    var y = parseInt(t.slice(0, 4), 10), m = parseInt(t.slice(5, 7), 10);
    var em = Math.ceil(m / 3) * 3;
    var last = new Date(y, em, 0).getDate();
    return y + "-" + ("0" + em).slice(-2) + "-" + last;
  }
  function inWindow(date, w, t) {
    if (w === "upcoming") return date >= t;
    if (w === "quarter") return date >= t && date <= quarterEnd(t);
    if (w === "past") return date < t;
    if (w === "90") { var d = new Date(t + "T00:00:00"); d.setDate(d.getDate() + 90); var e = d.getFullYear() + "-" + ("0" + (d.getMonth() + 1)).slice(-2) + "-" + ("0" + d.getDate()).slice(-2); return date >= t && date <= e; }
    return true;
  }
  function apply() {
    var t = today(), n = 0;
    var text = (q.value || "").trim().toLowerCase().split(/\s+/).filter(Boolean);
    items.forEach(function (it) {
      var d = it.getAttribute("data-date");
      var ok = inWindow(d, win.value, t);
      if (ok && prod.value) ok = it.getAttribute("data-product") === prod.value;
      if (ok && kind.value) ok = (" " + it.getAttribute("data-kind") + " ").indexOf(" " + kind.value + " ") >= 0;
      if (ok && text.length) { var hay = it.textContent.toLowerCase(); ok = text.every(function (w) { return hay.indexOf(w) >= 0; }); }
      it.hidden = !ok;
      if (ok) n++;
      var badge = it.querySelector("[data-rm-when]");
      if (badge) {
        var days = Math.round((new Date(d + "T00:00:00") - new Date(t + "T00:00:00")) / 86400000);
        badge.textContent = days === 0 ? "Today" : days > 0 ? "In " + days + " day" + (days === 1 ? "" : "s") : (-days) + " day" + (days === -1 ? "" : "s") + " ago";
        badge.className = "rm-when " + (days < 0 ? "rm-past" : days <= 30 ? "rm-soon" : "rm-later");
      }
    });
    groups.forEach(function (g) {
      var vis = Array.prototype.slice.call(g.querySelectorAll("[data-rm-item]")).some(function (it) { return !it.hidden; });
      g.hidden = !vis;
    });
    count.textContent = n + " of " + items.length + " changes shown";
    var empty = document.getElementById("rm-empty");
    if (empty) empty.hidden = n !== 0;
  }
  [q, prod, win, kind].forEach(function (e) { e.addEventListener("input", apply); e.addEventListener("change", apply); });
  document.getElementById("rm-reset").addEventListener("click", function () { q.value = ""; prod.value = ""; win.value = "upcoming"; kind.value = ""; apply(); });
  var form = root.querySelector("form");
  if (form) form.addEventListener("submit", function (e) { e.preventDefault(); apply(); });
  apply();
})();
