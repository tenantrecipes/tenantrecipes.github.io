/* UX Pack 3: JWT, Base64 & GUID Inspector (/tools/jwt-decoder.html). 100% client-side, no network requests.
   Decoding does not verify signatures. */
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  if (!$("jwt-in")) return;

  function b64urlToBytes(s) {
    s = s.replace(/-/g, "+").replace(/_/g, "/").replace(/\s+/g, "");
    if (/[^A-Za-z0-9+/=]/.test(s)) throw new Error("contains characters that are not valid in Base64");
    while (s.length % 4) s += "=";
    var bin = atob(s);
    var out = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  }
  function bytesToB64(bytes, url) {
    var bin = "";
    for (var i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
    var b = btoa(bin);
    return url ? b.replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "") : b;
  }
  var utf8 = new TextDecoder("utf-8", { fatal: true });

  var CLAIMS = {
    aud: "Audience: the resource the token is intended for (for example the app's client ID or https://graph.microsoft.com).",
    iss: "Issuer: the security token service that issued the token, for example https://login.microsoftonline.com/{tenant}/v2.0.",
    iat: "Issued at: time when the token was issued.",
    nbf: "Not before: time before which the token must not be accepted.",
    exp: "Expiration: time after which the token must not be accepted.",
    tid: "Tenant ID: the Microsoft Entra tenant (GUID) that issued the token / the user's home tenant.",
    oid: "Object ID: immutable identifier of the user or service principal in the tenant.",
    sub: "Subject: identifier for the user or principal, pairwise (unique per application).",
    upn: "User principal name of the signed-in user (may not always be present).",
    preferred_username: "Primary username shown for the user, often the UPN or email.",
    unique_name: "Human-readable identifier for the user (v1.0 tokens).",
    name: "Display name of the user.",
    scp: "Scopes: delegated permissions granted to the client app on behalf of the user (space-separated).",
    roles: "App roles assigned to the user, group or service principal (used for app permissions and role-based access).",
    appid: "Application (client) ID of the client app (v1.0 tokens).",
    azp: "Authorized party: application (client) ID of the client app (v2.0 tokens).",
    appidacr: "How the client authenticated: 0 public client, 1 client secret, 2 certificate.",
    azpacr: "How the client authenticated (v2.0): 0 public client, 1 client secret, 2 certificate.",
    ver: "Token version: 1.0 or 2.0.",
    amr: "Authentication methods used, for example pwd, mfa, rsa.",
    acr: "Authentication context class reference.",
    groups: "Group object IDs the user is a member of (only if group claims are configured).",
    wids: "Tenant-wide role template IDs of the user's directory roles.",
    ipaddr: "IP address the client used.",
    idtyp: "Token subject type, for example app for app-only tokens.",
    sid: "Session ID, used for per-session revocation.",
    uti: "Token identifier claim.",
    rh: "Internal claim used to revalidate tokens.",
    aio: "Internal claim used by Microsoft Entra ID.",
    xms_ftd: "Internal claim used by Microsoft Entra ID.",
    acct: "Account status in the tenant (ID tokens, optional).",
    nonce: "Value from the authentication request, used to mitigate replay (ID tokens).",
    email: "Email address of the user, if available.",
    given_name: "First name of the user.",
    family_name: "Surname of the user.",
    tenant_region_scope: "Region of the tenant.",
    ctry: "Country/region of the user, if present.",
    typ: "Token type (header), usually JWT.",
    alg: "Signing algorithm (header), for example RS256.",
    kid: "Key ID (header): which signing key was used.",
    x5t: "Certificate thumbprint (header) of the signing key."
  };
  var TIMES = { exp: 1, iat: 1, nbf: 1, auth_time: 1 };

  function fmtTime(sec) {
    var d = new Date(sec * 1000);
    if (isNaN(d.getTime())) return String(sec);
    return d.toLocaleString() + " (local) / " + d.toISOString() + " (UTC)";
  }
  function rel(sec) {
    var diff = sec * 1000 - Date.now(), a = Math.abs(diff), s;
    if (a < 60000) s = Math.round(a / 1000) + " s";
    else if (a < 3600000) s = Math.round(a / 60000) + " min";
    else if (a < 86400000) s = (a / 3600000).toFixed(1) + " h";
    else s = (a / 86400000).toFixed(1) + " days";
    return diff >= 0 ? "in " + s : s + " ago";
  }

  function setStatus(el, msg, kind) { el.textContent = msg; el.className = "p3-status" + (kind ? " " + kind : ""); }

  function decode() {
    var raw = $("jwt-in").value.trim().replace(/^Bearer\s+/i, "");
    var status = $("jwt-status"), out = $("jwt-out");
    out.hidden = true;
    if (!raw) { setStatus(status, "Paste a token or load the sample first.", "warn"); return; }
    if (raw.split(".").length === 5) { setStatus(status, "This looks like an encrypted token (JWE, 5 parts). Only signed JWTs (3 parts) can be decoded.", "err"); return; }
    var parts = raw.split(".");
    if (parts.length < 2 || parts.length > 3) { setStatus(status, "Not a JWT: expected header.payload.signature separated by dots (got " + parts.length + " part" + (parts.length === 1 ? "" : "s") + ").", "err"); return; }
    var header, payload;
    try { header = JSON.parse(utf8.decode(b64urlToBytes(parts[0]))); }
    catch (e) { setStatus(status, "Could not decode the header: " + e.message + ".", "err"); return; }
    try { payload = JSON.parse(utf8.decode(b64urlToBytes(parts[1]))); }
    catch (e) { setStatus(status, "Could not decode the payload: " + e.message + ".", "err"); return; }
    $("jwt-header").textContent = JSON.stringify(header, null, 2);
    $("jwt-payload").textContent = JSON.stringify(payload, null, 2);

    var tb = $("jwt-claims").querySelector("tbody");
    while (tb.firstChild) tb.removeChild(tb.firstChild);
    function row(k, v, meaning, cls) {
      var tr = document.createElement("tr");
      if (cls) tr.className = cls;
      [k, v, meaning].forEach(function (x, idx) {
        var td = document.createElement(idx === 0 ? "th" : "td");
        if (idx === 0) td.scope = "row";
        td.textContent = x;
        tr.appendChild(td);
      });
      tb.appendChild(tr);
    }
    Object.keys(header || {}).forEach(function (k) { row("header." + k, String(header[k]), CLAIMS[k] || "Header parameter."); });
    Object.keys(payload || {}).forEach(function (k) {
      var v = payload[k], shown = (v !== null && typeof v === "object") ? JSON.stringify(v) : String(v), cls = "";
      if (TIMES[k] && typeof v === "number") {
        shown = String(v) + " = " + fmtTime(v);
        if (k === "exp") {
          var expired = v * 1000 < Date.now();
          shown += expired ? " — EXPIRED (" + rel(v) + ")" : " — valid, expires " + rel(v);
          cls = expired ? "p3-expired" : "p3-valid";
        } else shown += " (" + rel(v) + ")";
      }
      row(k, shown, CLAIMS[k] || "No description in this tool; see the claims reference in Sources.");
    });
    var sig = parts.length === 3 && parts[2] ? "Signature present (" + parts[2].length + " characters), not verified." : "No signature part (unsigned token).";
    $("jwt-sig").textContent = sig + " Decoding only shows the contents; it does not prove the token is genuine.";
    out.hidden = false;
    var msg = "Decoded.";
    if (payload && typeof payload.exp === "number") msg += payload.exp * 1000 < Date.now() ? " The token is expired." : " The token has not expired.";
    else msg += " No exp claim found.";
    setStatus(status, msg, "ok");
  }

  function sample() {
    var now = Math.floor(Date.now() / 1000);
    var h = { typ: "JWT", alg: "RS256", kid: "sample-key-id" };
    var p = { aud: "https://graph.microsoft.com", iss: "https://sts.windows.net/11111111-2222-3333-4444-555555555555/",
      iat: now - 600, nbf: now - 600, exp: now + 3000, name: "Sample Admin", oid: "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
      preferred_username: "admin@contoso.com", scp: "User.Read Policy.Read.All", tid: "11111111-2222-3333-4444-555555555555",
      upn: "admin@contoso.com", ver: "1.0" };
    var enc = function (o) { return bytesToB64(new TextEncoder().encode(JSON.stringify(o)), true); };
    $("jwt-in").value = enc(h) + "." + enc(p) + ".c2FtcGxlLXNpZ25hdHVyZS1ub3QtcmVhbA";
    decode();
  }

  $("jwt-decode").addEventListener("click", decode);
  $("jwt-sample").addEventListener("click", sample);
  $("jwt-clear").addEventListener("click", function () { $("jwt-in").value = ""; $("jwt-out").hidden = true; setStatus($("jwt-status"), ""); });

  // Base64
  $("b64-encode").addEventListener("click", function () {
    var bytes = new TextEncoder().encode($("b64-text").value);
    $("b64-code").value = bytesToB64(bytes, $("b64-url").checked);
    setStatus($("b64-status"), "Encoded " + bytes.length + " UTF-8 byte" + (bytes.length === 1 ? "" : "s") + ".", "ok");
  });
  $("b64-decode").addEventListener("click", function () {
    try {
      var bytes = b64urlToBytes($("b64-code").value.trim());
      $("b64-text").value = utf8.decode(bytes);
      setStatus($("b64-status"), "Decoded " + bytes.length + " byte" + (bytes.length === 1 ? "" : "s") + " as UTF-8.", "ok");
    } catch (e) {
      setStatus($("b64-status"), "Could not decode: " + (e instanceof TypeError && /decode/i.test(e.message) ? "the bytes are not valid UTF-8 text" : e.message) + ".", "err");
    }
  });

  // GUID
  function guids() {
    var n = Math.max(1, Math.min(100, parseInt($("guid-n").value, 10) || 1));
    $("guid-n").value = n;
    var list = [];
    for (var i = 0; i < n; i++) {
      var g;
      if (window.crypto && crypto.randomUUID) g = crypto.randomUUID();
      else {
        var b = crypto.getRandomValues(new Uint8Array(16));
        b[6] = (b[6] & 0x0f) | 0x40; b[8] = (b[8] & 0x3f) | 0x80;
        var h = Array.prototype.map.call(b, function (x) { return (x + 0x100).toString(16).slice(1); }).join("");
        g = h.slice(0, 8) + "-" + h.slice(8, 12) + "-" + h.slice(12, 16) + "-" + h.slice(16, 20) + "-" + h.slice(20);
      }
      if ($("guid-upper").checked) g = g.toUpperCase();
      if ($("guid-braces").checked) g = "{" + g + "}";
      list.push(g);
    }
    $("guid-out").value = list.join("\n");
  }
  $("guid-gen").addEventListener("click", guids);
  $("guid-upper").addEventListener("change", function () { if ($("guid-out").value) guids(); });
  $("guid-braces").addEventListener("change", function () { if ($("guid-out").value) guids(); });
  $("guid-copy").addEventListener("click", function () {
    var btn = $("guid-copy"), label = btn.textContent;
    if (!$("guid-out").value) guids();
    var ok = function () { btn.textContent = "Copied"; setTimeout(function () { btn.textContent = label; }, 1500); };
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText($("guid-out").value).then(ok, function () {});
    else { $("guid-out").select(); try { document.execCommand("copy"); ok(); } catch (e) {} }
  });
  guids();
})();
