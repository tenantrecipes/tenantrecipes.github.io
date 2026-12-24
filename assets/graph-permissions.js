/* UX Pack 4: Microsoft Graph Permission Explorer (/tools/graph-permissions.html).
   Offline catalog embedded as JSON in the page (from the Microsoft Graph permissions reference). No network requests. */
(function () {
  "use strict";
  var T = window.TRP4, $ = T.$;
  var dataEl = $("gp-data");
  if (!dataEl) return;
  var DATA = JSON.parse(dataEl.textContent).permissions;
  var tbody = $("gp-rows");

  function typesOf(p) { return Object.keys(p.types); }
  function adminOf(p) { return typesOf(p).some(function (t) { return p.types[t].adminConsent; }); }

  function matches(p) {
    var q = $("gp-q").value.trim().toLowerCase();
    var ty = $("gp-type").value, wl = $("gp-workload").value, ad = $("gp-admin").value;
    if (ty && typesOf(p).indexOf(ty) < 0) return false;
    if (wl && p.workloads.indexOf(wl) < 0) return false;
    if (ad === "yes" && !adminOf(p)) return false;
    if (ad === "no" && adminOf(p)) return false;
    if (ad === "delegated-no" && !(p.types.delegated && !p.types.delegated.adminConsent)) return false;
    if (!q) return true;
    var hay = [p.name, p.note, p.prefer, p.workloads.join(" ")].concat(typesOf(p).map(function (t) { return p.types[t].display + " " + p.types[t].id; })).join(" ").toLowerCase();
    return q.split(/\s+/).every(function (w) { return hay.indexOf(w) >= 0; });
  }

  function typeCell(p, t) {
    var td = T.el("td");
    var x = p.types[t];
    if (!x) { td.appendChild(T.el("span", "fine", "Not available")); return td; }
    td.appendChild(T.el("div", "", x.display));
    td.appendChild(T.el("div", "fine", x.adminConsent ? "Admin consent required" : "Admin consent not required"));
    var code = T.el("code", "p4-id", x.id);
    td.appendChild(code);
    return td;
  }

  function render() {
    T.clear(tbody);
    var list = DATA.filter(matches);
    list.forEach(function (p) {
      var tr = T.el("tr");
      var th = T.el("th"); th.scope = "row";
      th.appendChild(T.el("code", "", p.name));
      var b = T.el("button", "p4-copybtn", "Copy"); b.type = "button"; b.setAttribute("data-gp-copy", p.name);
      b.setAttribute("aria-label", "Copy " + p.name);
      th.appendChild(b);
      th.appendChild(T.el("div", "fine", p.workloads.join(", ")));
      tr.appendChild(th);
      tr.appendChild(typeCell(p, "delegated"));
      tr.appendChild(typeCell(p, "application"));
      var g = T.el("td");
      g.appendChild(T.el("div", "", p.note));
      if (p.prefer) { var s = T.el("div", "fine"); s.appendChild(document.createTextNode("Narrower option: ")); s.appendChild(T.el("code", "", p.prefer)); g.appendChild(s); }
      tr.appendChild(g);
      tbody.appendChild(tr);
    });
    $("gp-count").textContent = list.length + " of " + DATA.length + " permissions shown";
  }

  ["gp-q", "gp-type", "gp-workload", "gp-admin"].forEach(function (id) {
    $(id).addEventListener("input", render);
    $(id).addEventListener("change", render);
  });
  $("gp-reset").addEventListener("click", function () {
    $("gp-q").value = ""; $("gp-type").value = ""; $("gp-workload").value = ""; $("gp-admin").value = ""; render();
  });
  tbody.addEventListener("click", function (ev) {
    var b = ev.target.closest("[data-gp-copy]");
    if (b) T.copyText(b.getAttribute("data-gp-copy"), b, "gp-status", b.getAttribute("data-gp-copy"));
  });
  $("gp-copy-list").addEventListener("click", function () {
    var list = DATA.filter(matches).map(function (p) { return p.name; });
    if (!list.length) { T.setStatus("gp-status", "No permissions match the current filters.", "warn"); return; }
    T.copyText(list.join("\n"), $("gp-copy-list"), "gp-status", list.length + " permission names");
  });
  render();
})();
