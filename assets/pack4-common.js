/* UX Pack 4: shared helpers for the client-side admin tools. 100% local, no network requests. */
(function (root) {
  "use strict";
  function $(id) { return document.getElementById(id); }
  function setStatus(el, msg, kind) {
    if (typeof el === "string") el = $(el);
    if (!el) return;
    el.textContent = msg || "";
    el.classList.remove("ok", "err", "warn");
    if (kind) el.classList.add(kind);
  }
  function fallbackCopy(t) {
    var ta = document.createElement("textarea");
    ta.value = t;
    ta.setAttribute("readonly", "");
    ta.className = "p4-offscreen";
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    document.body.removeChild(ta);
    return ok;
  }
  function copyText(t, btn, statusEl, label) {
    var done = function () {
      if (btn) {
        var old = btn.textContent;
        btn.textContent = "Copied";
        setTimeout(function () { btn.textContent = old; }, 1400);
      }
      if (statusEl) setStatus(statusEl, (label || "Output") + " copied to the clipboard.", "ok");
    };
    var fail = function () {
      if (fallbackCopy(t)) { done(); return; }
      if (statusEl) setStatus(statusEl, "Copy failed: select the text and copy it manually.", "warn");
    };
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(t).then(done, fail);
    else fail();
  }
  function download(name, text, type) {
    var blob = new Blob([text], { type: (type || "text/plain") + ";charset=utf-8" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = name;
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); document.body.removeChild(a); }, 500);
  }
  function clear(el) { while (el && el.firstChild) el.removeChild(el.firstChild); }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined && text !== null) e.textContent = String(text);
    return e;
  }
  function slug(s) { return String(s || "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "output"; }
  var GUID = /^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$/;
  function store(key, value) {
    try {
      if (value === undefined) { var v = localStorage.getItem(key); return v ? JSON.parse(v) : null; }
      if (value === null) localStorage.removeItem(key); else localStorage.setItem(key, JSON.stringify(value));
    } catch (e) { return null; }
  }
  root.TRP4 = { $: $, setStatus: setStatus, copyText: copyText, download: download, clear: clear, el: el, slug: slug, GUID: GUID, store: store };
})(window);
