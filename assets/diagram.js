/* UX Pack 3: interactive architecture diagram (build-time SVG from build_pack3.py). CSP-safe: no inline styles. */
(function () {
  "use strict";
  function setup(root) {
    var dataEl = root.querySelector("[data-dg-data]");
    var detail = root.querySelector("[data-dg-detail]");
    if (!dataEl || !detail) return;
    var data;
    try { data = JSON.parse(dataEl.textContent); } catch (e) { return; }
    var nodes = Array.prototype.slice.call(root.querySelectorAll("[data-dg]"));
    var picks = Array.prototype.slice.call(root.querySelectorAll("[data-dg-pick]"));

    function select(id) {
      var d = data[id];
      if (!d) return;
      nodes.forEach(function (n) {
        var on = n.getAttribute("data-dg") === id;
        n.classList.toggle("on", on);
        n.setAttribute("aria-pressed", on ? "true" : "false");
      });
      picks.forEach(function (b) { b.classList.toggle("on", b.getAttribute("data-dg-pick") === id); });
      while (detail.firstChild) detail.removeChild(detail.firstChild);
      var h = document.createElement("strong");
      h.textContent = d.t;
      var p = document.createElement("p");
      p.textContent = d.d;
      detail.appendChild(h);
      detail.appendChild(p);
    }

    nodes.forEach(function (n) {
      var id = n.getAttribute("data-dg");
      n.setAttribute("aria-label", (data[id] ? data[id].t : id) + ": show details");
      n.addEventListener("click", function () { select(id); });
      n.addEventListener("keydown", function (ev) {
        if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); select(id); }
      });
    });
    picks.forEach(function (b) { b.addEventListener("click", function () { select(b.getAttribute("data-dg-pick")); }); });
    select(root.getAttribute("data-dg-default") || (nodes[0] && nodes[0].getAttribute("data-dg")));
    root.classList.add("dg-ready");
  }
  function init() { document.querySelectorAll("[data-diagram]").forEach(setup); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
