/* UX Pack 4: JSON Comparison / Diff Tool (/tools/json-diff.html). 100% client-side.
   Compares two JSON documents by path. Object key order is ignored; arrays are compared item by item,
   optionally matched by a key such as "id" or "displayName". */
(function () {
  "use strict";
  var T = window.TRP4, $ = T.$;
  if (!$("jd-a")) return;

  function parseErr(text, label) {
    try { return { value: JSON.parse(text) }; }
    catch (e) {
      var msg = (e.message || String(e)).replace(/\s*\(line \d+,? column \d+\)\s*$/, "");
      var m = /position (\d+)/.exec(msg);
      if (m) {
        var pos = parseInt(m[1], 10), before = text.slice(0, pos);
        var line = before.split("\n").length, col = pos - before.lastIndexOf("\n");
        msg += " (line " + line + ", column " + col + ")";
      }
      return { error: label + ": " + msg };
    }
  }

  function typeOf(v) { return v === null ? "null" : Array.isArray(v) ? "array" : typeof v; }
  function show(v) { var s = JSON.stringify(v); if (s === undefined) s = String(v); return s.length > 300 ? s.slice(0, 300) + "…" : s; }
  function joinPath(base, key) {
    if (typeof key === "number") return base + "[" + key + "]";
    return /^[A-Za-z_$][\w$]*$/.test(key) ? (base ? base + "." + key : key) : base + "[" + JSON.stringify(key) + "]";
  }

  function diff(a, b, path, out, opts) {
    var ta = typeOf(a), tb = typeOf(b);
    if (ta !== tb) { out.push({ kind: "changed", path: path || "$", a: a, b: b }); return; }
    if (ta === "object") {
      var keys = Object.keys(a).concat(Object.keys(b).filter(function (k) { return !Object.prototype.hasOwnProperty.call(a, k); }));
      if (opts.sortKeys) keys.sort();
      keys.forEach(function (k) {
        var ina = Object.prototype.hasOwnProperty.call(a, k), inb = Object.prototype.hasOwnProperty.call(b, k);
        var p = joinPath(path, k);
        if (ina && !inb) out.push({ kind: "removed", path: p, a: a[k] });
        else if (!ina && inb) out.push({ kind: "added", path: p, b: b[k] });
        else diff(a[k], b[k], p, out, opts);
      });
      return;
    }
    if (ta === "array") {
      var mk = opts.matchKey;
      var keyed = mk && a.concat(b).every(function (x) { return x && typeof x === "object" && !Array.isArray(x) && Object.prototype.hasOwnProperty.call(x, mk); });
      if (keyed) {
        var ma = {}, mb = {}, order = [];
        a.forEach(function (x) { var k = String(x[mk]); if (!(k in ma)) order.push(k); ma[k] = x; });
        b.forEach(function (x) { var k = String(x[mk]); if (order.indexOf(k) < 0) order.push(k); mb[k] = x; });
        order.forEach(function (k) {
          var p = path + "[" + mk + "=" + k + "]";
          if (k in ma && !(k in mb)) out.push({ kind: "removed", path: p, a: ma[k] });
          else if (!(k in ma) && k in mb) out.push({ kind: "added", path: p, b: mb[k] });
          else diff(ma[k], mb[k], p, out, opts);
        });
        return;
      }
      var n = Math.max(a.length, b.length);
      for (var i = 0; i < n; i++) {
        var p2 = joinPath(path, i);
        if (i >= a.length) out.push({ kind: "added", path: p2, b: b[i] });
        else if (i >= b.length) out.push({ kind: "removed", path: p2, a: a[i] });
        else diff(a[i], b[i], p2, out, opts);
      }
      return;
    }
    if (a !== b) out.push({ kind: "changed", path: path || "$", a: a, b: b });
  }

  function sortDeep(v) {
    if (Array.isArray(v)) return v.map(sortDeep);
    if (v && typeof v === "object") { var o = {}; Object.keys(v).sort().forEach(function (k) { o[k] = sortDeep(v[k]); }); return o; }
    return v;
  }

  var last = null;
  function run() {
    var A = $("jd-a").value, B = $("jd-b").value;
    var tb = $("jd-rows");
    T.clear(tb);
    if (!A.trim() || !B.trim()) { T.setStatus("jd-status", "Paste JSON in both boxes, or load the sample.", "warn"); $("jd-summary").textContent = ""; last = null; return; }
    var pa = parseErr(A, "Document A"), pb = parseErr(B, "Document B");
    if (pa.error || pb.error) {
      T.setStatus("jd-status", [pa.error, pb.error].filter(Boolean).join(" · "), "err");
      $("jd-summary").textContent = ""; last = null; return;
    }
    var opts = { matchKey: $("jd-match").value.trim(), sortKeys: true };
    var out = [];
    diff(pa.value, pb.value, "", out, opts);
    var c = { added: 0, removed: 0, changed: 0 };
    out.forEach(function (d) {
      c[d.kind]++;
      var tr = T.el("tr", "jd-" + d.kind);
      tr.appendChild(T.el("td", "jd-kind", d.kind === "added" ? "Added" : d.kind === "removed" ? "Removed" : "Changed"));
      var p = T.el("td"); p.appendChild(T.el("code", "", d.path)); tr.appendChild(p);
      var oa = T.el("td", "jd-old"); if (d.kind !== "added") oa.appendChild(T.el("code", "", show(d.a))); tr.appendChild(oa);
      var nb = T.el("td", "jd-new"); if (d.kind !== "removed") nb.appendChild(T.el("code", "", show(d.b))); tr.appendChild(nb);
      tb.appendChild(tr);
    });
    last = { differences: out, counts: c };
    $("jd-summary").textContent = out.length ? c.added + " added · " + c.removed + " removed · " + c.changed + " changed" : "";
    var sameText = JSON.stringify(sortDeep(pa.value)) === JSON.stringify(sortDeep(pb.value));
    if (!out.length) T.setStatus("jd-status", sameText ? "The documents are identical (key order ignored)." : "No differences found.", "ok");
    else T.setStatus("jd-status", out.length + " difference" + (out.length === 1 ? "" : "s") + " found.", "warn");
    $("jd-norm-a").textContent = JSON.stringify(sortDeep(pa.value), null, 2);
    $("jd-norm-b").textContent = JSON.stringify(sortDeep(pb.value), null, 2);
  }

  var SAMPLE_A = {
    "displayName": "CA001: Require MFA for all users",
    "state": "enabledForReportingButNotEnforced",
    "conditions": {
      "clientAppTypes": ["all"],
      "applications": { "includeApplications": ["All"] },
      "users": { "includeUsers": ["All"], "excludeGroups": ["11111111-1111-1111-1111-111111111111"] }
    },
    "grantControls": { "operator": "OR", "builtInControls": ["mfa"] }
  };
  var SAMPLE_B = {
    "state": "enabled",
    "displayName": "CA001: Require MFA for all users",
    "conditions": {
      "applications": { "includeApplications": ["All"], "excludeApplications": ["22222222-2222-2222-2222-222222222222"] },
      "clientAppTypes": ["all"],
      "users": { "includeUsers": ["All"], "excludeGroups": [] },
      "signInRiskLevels": []
    },
    "grantControls": { "operator": "OR", "authenticationStrength": { "id": "00000000-0000-0000-0000-000000000004" } }
  };

  $("jd-run").addEventListener("click", run);
  $("jd-match").addEventListener("change", run);
  $("jd-sample").addEventListener("click", function () {
    $("jd-a").value = JSON.stringify(SAMPLE_A, null, 2);
    $("jd-b").value = JSON.stringify(SAMPLE_B, null, 2);
    run();
  });
  $("jd-swap").addEventListener("click", function () { var t = $("jd-a").value; $("jd-a").value = $("jd-b").value; $("jd-b").value = t; run(); });
  $("jd-clear").addEventListener("click", function () {
    $("jd-a").value = ""; $("jd-b").value = ""; T.clear($("jd-rows")); $("jd-norm-a").textContent = ""; $("jd-norm-b").textContent = "";
    $("jd-summary").textContent = ""; T.setStatus("jd-status", ""); last = null;
  });
  $("jd-copy").addEventListener("click", function () {
    if (!last) { T.setStatus("jd-status", "Run a comparison first.", "warn"); return; }
    var lines = ["Change\tPath\tA (old)\tB (new)"].concat(last.differences.map(function (d) {
      return d.kind + "\t" + d.path + "\t" + (d.kind === "added" ? "" : JSON.stringify(d.a)) + "\t" + (d.kind === "removed" ? "" : JSON.stringify(d.b));
    }));
    T.copyText(lines.join("\n"), $("jd-copy"), "jd-status", "Diff");
  });
  $("jd-download").addEventListener("click", function () {
    if (!last) { T.setStatus("jd-status", "Run a comparison first.", "warn"); return; }
    T.download("json-diff.json", JSON.stringify(last, null, 2) + "\n", "application/json");
    T.setStatus("jd-status", "Diff downloaded as JSON.", "ok");
  });
  [$("jd-a"), $("jd-b")].forEach(function (ta) {
    ta.addEventListener("keydown", function (ev) { if ((ev.ctrlKey || ev.metaKey) && ev.key === "Enter") { ev.preventDefault(); run(); } });
  });
})();
