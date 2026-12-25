/* UX Pack 3: JSON Formatter & Validator (/tools/json-formatter.html). 100% client-side, no network requests.
   Includes a small strict RFC 8259 parser so errors report exact line and column in every browser. */
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  if (!$("jf-in")) return;

  function JsonError(msg, pos) { this.message = msg; this.pos = pos; }

  function parse(text) {
    var i = 0, n = text.length;
    function err(msg, pos) { throw new JsonError(msg, pos === undefined ? i : pos); }
    function ws() { while (i < n && (text[i] === " " || text[i] === "\t" || text[i] === "\n" || text[i] === "\r")) i++; }
    function str() {
      var start = i;
      i++;
      var out = "";
      while (true) {
        if (i >= n) err("Unterminated string", start);
        var c = text[i];
        if (c === '"') { i++; return out; }
        if (c === "\\") {
          var e = text[i + 1];
          if (e === undefined) err("Unterminated escape sequence", i);
          var simple = { '"': '"', "\\": "\\", "/": "/", b: "\b", f: "\f", n: "\n", r: "\r", t: "\t" };
          if (Object.prototype.hasOwnProperty.call(simple, e)) { out += simple[e]; i += 2; continue; }
          if (e === "u") {
            var hex = text.substr(i + 2, 4);
            if (!/^[0-9a-fA-F]{4}$/.test(hex)) err("Invalid \\u escape (expected 4 hex digits)", i);
            out += String.fromCharCode(parseInt(hex, 16)); i += 6; continue;
          }
          err('Invalid escape sequence "' + '\\' + e + '"', i);
        }
        if (c.charCodeAt(0) < 0x20) err("Unescaped control character in string", i);
        out += c; i++;
      }
    }
    function num() {
      var m = /^-?(0|[1-9]\d*)(\.\d+)?([eE][+-]?\d+)?/.exec(text.slice(i));
      if (!m) err("Invalid number");
      if (/^-?0\d/.test(m[0])) err("Leading zeros are not allowed in numbers");
      i += m[0].length;
      return Number(m[0]);
    }
    function value(depth) {
      if (depth > 500) err("Nesting is too deep");
      ws();
      if (i >= n) err("Unexpected end of input (expected a value)");
      var c = text[i];
      if (c === "{") return obj(depth);
      if (c === "[") return arr(depth);
      if (c === '"') return str();
      if (c === "-" || (c >= "0" && c <= "9")) return num();
      if (text.substr(i, 4) === "true") { i += 4; return true; }
      if (text.substr(i, 5) === "false") { i += 5; return false; }
      if (text.substr(i, 4) === "null") { i += 4; return null; }
      if (c === "'") err("Strings must use double quotes");
      err("Unexpected character '" + c + "'");
    }
    function obj(depth) {
      var o = {}, start = i;
      i++; ws();
      if (text[i] === "}") { i++; return o; }
      while (true) {
        ws();
        if (i >= n) err("Unexpected end of input (object not closed)", start);
        if (text[i] === "}") err("Trailing comma is not allowed", i);
        if (text[i] !== '"') err(text[i] === "'" ? "Property names must use double quotes" : "Expected a property name in double quotes");
        var k = str();
        ws();
        if (text[i] !== ":") err("Expected ':' after property name");
        i++;
        o[k] = value(depth + 1);
        ws();
        if (text[i] === ",") { i++; continue; }
        if (text[i] === "}") { i++; return o; }
        if (i >= n) err("Unexpected end of input (object not closed)", start);
        err("Expected ',' or '}'");
      }
    }
    function arr(depth) {
      var a = [], start = i;
      i++; ws();
      if (text[i] === "]") { i++; return a; }
      while (true) {
        ws();
        if (text[i] === "]") err("Trailing comma is not allowed", i);
        a.push(value(depth + 1));
        ws();
        if (text[i] === ",") { i++; continue; }
        if (text[i] === "]") { i++; return a; }
        if (i >= n) err("Unexpected end of input (array not closed)", start);
        err("Expected ',' or ']'");
      }
    }
    if (text.charCodeAt(0) === 0xFEFF) i = 1;
    var v = value(0);
    ws();
    if (i < n) err("Unexpected content after the end of the JSON value");
    return v;
  }

  function lineCol(text, pos) {
    var line = 1, col = 1;
    for (var k = 0; k < pos && k < text.length; k++) {
      if (text[k] === "\n") { line++; col = 1; } else col++;
    }
    return { line: line, col: col };
  }

  function sortKeys(v) {
    if (Array.isArray(v)) return v.map(sortKeys);
    if (v && typeof v === "object") {
      var o = {};
      Object.keys(v).sort().forEach(function (k) { Object.defineProperty(o, k, { value: sortKeys(v[k]), enumerable: true, writable: true, configurable: true }); });
      return o;
    }
    return v;
  }

  function stats(v) {
    var keys = 0, depth = 0;
    (function walk(x, d) {
      if (d > depth) depth = d;
      if (Array.isArray(x)) x.forEach(function (y) { walk(y, d + 1); });
      else if (x && typeof x === "object") { Object.keys(x).forEach(function (k) { keys++; walk(x[k], d + 1); }); }
    })(v, 1);
    return keys + " propert" + (keys === 1 ? "y" : "ies") + ", nesting depth " + depth;
  }

  var input = $("jf-in"), output = $("jf-out"), status = $("jf-status");
  function indent() { var r = document.querySelector('input[name="jf-indent"]:checked'); return r ? Number(r.value) : 2; }
  function setStatus(msg, kind) { status.textContent = msg; status.className = "p3-status" + (kind ? " " + kind : ""); }

  function run(mode) {
    var text = input.value;
    if (!text.trim()) { output.value = ""; setStatus("Paste JSON or load an example first.", "warn"); return; }
    var v;
    try { v = parse(text); }
    catch (e) {
      if (!(e instanceof JsonError)) throw e;
      var lc = lineCol(text, e.pos);
      output.value = "";
      setStatus("Invalid JSON at line " + lc.line + ", column " + lc.col + ": " + e.message + ".", "err");
      return;
    }
    if (mode === "validate") { setStatus("Valid JSON (" + stats(v) + ").", "ok"); return; }
    if (mode === "minify") output.value = JSON.stringify(v);
    else if (mode === "sort") output.value = JSON.stringify(sortKeys(v), null, indent());
    else output.value = JSON.stringify(v, null, indent());
    var verb = mode === "minify" ? "Minified" : mode === "sort" ? "Sorted keys and formatted" : "Formatted";
    setStatus(verb + ": valid JSON (" + stats(v) + "), " + output.value.length + " characters.", "ok");
  }

  function copyText(t, btn) {
    var label = btn.textContent;
    function ok() { btn.textContent = "Copied"; setTimeout(function () { btn.textContent = label; }, 1500); }
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(t).then(ok, function () { setStatus("Copy failed: select the output and copy it manually.", "warn"); });
    else { output.select(); try { document.execCommand("copy"); ok(); } catch (e) {} }
  }

  function download(name, text, type) {
    var blob = new Blob([text], { type: type || "application/json" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
  }

  var EXAMPLES = {
    ca: {
      displayName: "CA001: Require MFA for all users (report-only)",
      state: "enabledForReportingButNotEnforced",
      conditions: {
        users: { includeUsers: ["All"], excludeGroups: ["00000000-0000-0000-0000-000000000000"] },
        applications: { includeApplications: ["All"] },
        clientAppTypes: ["all"]
      },
      grantControls: { operator: "OR", builtInControls: ["mfa"] }
    },
    oma: {
      displayName: "Windows: example custom OMA-URI profile",
      description: "Illustrative structure of an Intune custom device configuration profile.",
      "@odata.type": "#microsoft.graph.windows10CustomConfiguration",
      omaSettings: [
        { "@odata.type": "#microsoft.graph.omaSettingInteger", displayName: "Example integer setting", omaUri: "./Device/Vendor/MSFT/Policy/Config/Example/Setting", value: 1 },
        { "@odata.type": "#microsoft.graph.omaSettingString", displayName: "Example string setting", omaUri: "./Device/Vendor/MSFT/Policy/Config/Example/Text", value: "Enabled" }
      ]
    },
    graph: {
      "@odata.context": "https://graph.microsoft.com/v1.0/$metadata#subscribedSkus",
      value: [
        { skuId: "11111111-1111-1111-1111-111111111111", skuPartNumber: "SPE_E3", capabilityStatus: "Enabled", consumedUnits: 42, prepaidUnits: { enabled: 50, suspended: 0, warning: 0, lockedOut: 0 } },
        { skuId: "22222222-2222-2222-2222-222222222222", skuPartNumber: "Microsoft_Teams_Enterprise_New", capabilityStatus: "Enabled", consumedUnits: 10, prepaidUnits: { enabled: 25, suspended: 0, warning: 0, lockedOut: 0 } }
      ]
    }
  };

  $("jf-format").addEventListener("click", function () { run("format"); });
  $("jf-minify").addEventListener("click", function () { run("minify"); });
  $("jf-validate").addEventListener("click", function () { run("validate"); });
  $("jf-sort").addEventListener("click", function () { run("sort"); });
  document.querySelectorAll('input[name="jf-indent"]').forEach(function (r) {
    r.addEventListener("change", function () { if (output.value && output.value.indexOf("\n") >= 0) run("format"); });
  });
  $("jf-copy").addEventListener("click", function () {
    if (!output.value) { setStatus("Nothing to copy yet.", "warn"); return; }
    copyText(output.value, $("jf-copy"));
  });
  $("jf-download").addEventListener("click", function () {
    if (!output.value) { setStatus("Nothing to download yet.", "warn"); return; }
    download("formatted.json", output.value);
  });
  $("jf-clear").addEventListener("click", function () { input.value = ""; output.value = ""; setStatus(""); input.focus(); });
  document.querySelectorAll("[data-jf-example]").forEach(function (b) {
    b.addEventListener("click", function () {
      input.value = JSON.stringify(EXAMPLES[b.getAttribute("data-jf-example")], null, indent());
      run("format");
    });
  });
  input.addEventListener("keydown", function (ev) {
    if ((ev.ctrlKey || ev.metaKey) && ev.key === "Enter") { ev.preventDefault(); run("format"); }
  });
})();
