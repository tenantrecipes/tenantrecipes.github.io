/* Tenant Recipes: "Download as PDF" + "Email me the PDF" for guides and interactive checks (draft 2026-12-16).
   The PDF is made by the browser's own print dialog ("Save as PDF"), styled by the @media print rules in style.css.
   No third-party libraries, no inline code, nothing leaves the browser from the PDF button.
   The e-mail form only talks to the report Worker when data-email-mode="on" (PDF_EMAIL_MODE in site_config.py). */
(function () {
  "use strict";
  var box = document.getElementById("tr-pdf");
  if (!box) return;
  var isTool = box.getAttribute("data-kind") === "tool";
  var status = document.getElementById("tr-pdf-status");

  function resultEl() {
    var ids = ["sc-out", "sa-out", "mdc-out"];
    for (var i = 0; i < ids.length; i++) { var e = document.getElementById(ids[i]); if (e && e.children.length) return e; }
    return null;
  }
  function say(t) { if (status) status.textContent = t; }

  /* open collapsed <details> (e.g. "Official sources") while printing, restore afterwards */
  var opened = [];
  function beforePrint() {
    opened = [];
    document.body.classList.toggle("tr-pdf-has-result", isTool && !!resultEl());
    document.querySelectorAll("details:not([open])").forEach(function (d) { if (!d.closest(".tr-pdf")) { d.open = true; opened.push(d); } });
    var h = document.querySelector(".tr-pdfh-date");
    if (h) h.textContent = new Date().toISOString().slice(0, 10);
  }
  function afterPrint() { opened.forEach(function (d) { d.open = false; }); opened = []; }
  window.addEventListener("beforeprint", beforePrint);
  window.addEventListener("afterprint", afterPrint);

  var btn = document.getElementById("tr-pdf-btn");
  if (btn) btn.addEventListener("click", function () {
    if (isTool && !resultEl()) { say("Run the check first. The PDF then includes your results."); return; }
    say("");
    var t = document.title, h1 = document.querySelector("h1");
    var name = (h1 ? h1.textContent : t).replace(/\s+/g, " ").trim().slice(0, 90);
    var res = isTool ? resultEl() : null;
    var dom = res && res.querySelector("h2");
    document.title = name + (dom && isTool ? " - " + dom.textContent.trim().slice(0, 60) : "") + " - Tenant Recipes";
    var restore = function () { document.title = t; window.removeEventListener("afterprint", restore); };
    window.addEventListener("afterprint", restore);
    window.print();
  });

  /* ---------- e-mail form ---------- */
  var form = document.getElementById("tr-pdf-mail");
  if (!form) return;
  var mode = box.getAttribute("data-email-mode") || "soon";
  var mailStatus = document.getElementById("tr-pdf-mail-status");
  form.addEventListener("submit", function (ev) {
    ev.preventDefault();
    if (mode !== "on") { mailStatus.textContent = "Emailing the PDF is coming soon. Nothing was sent."; return; }
    var email = form.elements.email.value.trim();
    var send = form.elements.send.checked === true;
    var newsletter = form.elements.newsletter.checked === true;   /* optional, never required */
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) { mailStatus.textContent = "Enter a valid email address."; return; }
    if (!send) { mailStatus.textContent = "Tick \u201cSend me this report by email\u201d to get the PDF by email."; return; }
    if (isTool && !resultEl()) { mailStatus.textContent = "Run the check first."; return; }
    var endpoint = (box.getAttribute("data-endpoint") || "").replace(/\/$/, "");
    if (!endpoint) { mailStatus.textContent = "The email service is not available, so nothing was sent."; return; }
    var body = { email: email, send: send, newsletter: newsletter,
      page: { kind: isTool ? "tool" : "guide", path: location.pathname, title: document.title },
      website: form.elements.website ? form.elements.website.value : "" };
    mailStatus.textContent = "Sending request\u2026";
    fetch(endpoint + "/api/report-request", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body), credentials: "omit", referrerPolicy: "no-referrer" })
      .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, status: r.status, j: j }; }); })
      .then(function (x) {
        if (x.status === 503) mailStatus.textContent = "Emailing the PDF is not available yet. Nothing was sent. You can use \u201cDownload as PDF\u201d instead.";
        else if (x.ok && x.j.ok) mailStatus.textContent = "Check your inbox: confirm via the link in the email to receive the PDF.";
        else mailStatus.textContent = "The request could not be processed. Please try again later.";
      })
      .catch(function () { mailStatus.textContent = "The email service could not be reached. Nothing was sent."; });
  });
})();
