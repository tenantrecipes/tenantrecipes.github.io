/* Tenant Recipes contact form. Usage (contact page only):
   <script src="/assets/tr-contact.js" data-endpoint="https://tr-contact.tenantrecipes.workers.dev" data-sitekey="TURNSTILE_SITEKEY" defer></script>
   Nothing third-party loads until the visitor starts filling in the form. Server messages are shown as TEXT (no HTML injection). */
(() => {
  const me = document.currentScript;
  const API = (me.dataset.endpoint || "").replace(/\/$/, "");
  const SITEKEY = me.dataset.sitekey || "";
  const $ = id => document.getElementById(id);
  const form = $("cf-form"), send = $("cf-send"), status = $("cf-status"), ts = $("cf-ts"), msg = $("cf-message"), count = $("cf-count");

  // Cards link to ?topic=outdated#contact-form (hash also accepted as #topic=outdated).
  // The hash scrolls to the form without JS; this sets the matching <select> value when JS runs.
  const TOPICS = new Set(["error", "outdated", "broken-link", "topic", "sponsorship", "security", "other"]);
  function topicFromPage() {
    const fromQuery = new URLSearchParams(location.search).get("topic") || "";
    const h = (location.hash || "").replace(/^#/, "");
    let fromHash = "";
    if (h.startsWith("topic=")) {
      try { fromHash = decodeURIComponent(h.slice(6).split("&")[0]); } catch { fromHash = ""; }
    }
    const raw = fromQuery || fromHash;
    return TOPICS.has(raw) ? raw : "";
  }
  (function applyTopic() {
    const cat = $("cf-category");
    const topic = topicFromPage();
    if (!cat || !topic) return;
    if (![...cat.options].some(o => o.value === topic)) return;
    cat.value = topic;
    const section = $("contact-form") || form;
    if (section && section.scrollIntoView) section.scrollIntoView({ block: "start" });
    try { cat.focus({ preventScroll: true }); } catch { cat.focus(); }
  })();

  if (!form || !API || !SITEKEY) return;
  const FIELDS = ["name", "email", "category", "subject", "message"];
  const input = n => $("cf-" + n);
  const NOTES = {
    "slow-down": "Too many attempts in a short time. Please wait a minute and try again.",
    "limit": "You have reached today's limit for messages from this connection. Please try again tomorrow, or use a GitHub issue.",
    "paused-today": "The form has reached its daily limit. Please try again tomorrow, or use a GitHub issue.",
    "paused": "The contact form is paused right now. Please use a GitHub issue instead.",
    "not-configured": "The contact form is not available right now. Please use a GitHub issue instead.",
    "turnstile-failed": "The human check failed or expired. Please try again.",
    "too-large": "The message is too large. Please shorten it.",
    "mail-failed": "The message could not be delivered right now. Please try again later, or use a GitHub issue.",
  };
  let widgetId = null, token = "", tsLoading = null, busy = false, started = false;

  // form is enabled by the build only when live; the "needs JavaScript" notice goes away now that JS runs
  const nojs = $("cf-nojs"); if (nojs) nojs.hidden = true;
  form.dataset.js = "1";

  const show = (kind, text) => { status.hidden = false; status.className = `cf-status cf-${kind}`; status.textContent = text; };
  const clearErrors = () => { for (const n of FIELDS) { const e = $(`cf-${n}-e`); if (e) { e.hidden = true; e.textContent = ""; } input(n)?.removeAttribute("aria-invalid"); } status.hidden = true; status.textContent = ""; };
  const fieldError = (n, text) => { const e = $(`cf-${n}-e`); if (e) { e.textContent = text; e.hidden = false; } input(n)?.setAttribute("aria-invalid", "true"); };

  const EMAIL = /^[^\s@<>,;:"'()[\]\\]{1,64}@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)+$/;
  const LINKS = /(?:https?:\/\/|www\.)\S+/gi;
  function localCheck() {
    const bad = {};
    const email = input("email").value.trim(), m = msg.value.trim();
    if (!input("category").value) bad.category = "Please choose a topic.";
    if (email && (email.length > 254 || !EMAIL.test(email))) bad.email = "That does not look like a valid email address. Leave it empty if you do not want a reply.";
    if (m.length < 10) bad.message = "Please write at least 10 characters.";
    else if (m.length > 2000) bad.message = "Please keep the message under 2000 characters.";
    else if (((m + " " + input("subject").value).match(LINKS) || []).length > 2) bad.message = "Please include at most 2 links.";
    return bad;
  }
  const SERVER_TEXT = { category: "Please choose a topic.", email: "That does not look like a valid email address.", message: "Please write between 10 and 2000 characters, with at most 2 links.", name: "That name is too long.", subject: "That subject is too long.", links: "Please include at most 2 links." };

  function loadTurnstile() {                 // lazy: only after the visitor starts using the form
    if (tsLoading) return tsLoading;
    tsLoading = new Promise((res, rej) => {
      const render = () => {
        try {
          widgetId = window.turnstile.render(ts, { sitekey: SITEKEY, action: "contact", callback: t => { token = t; }, "expired-callback": () => { token = ""; }, "error-callback": () => { token = ""; } });
          res();
        } catch (e) { rej(e); }
      };
      if (window.turnstile) return render();
      window.trcfTsLoad = render;
      const s = document.createElement("script");
      s.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit&onload=trcfTsLoad"; s.async = true;
      s.onerror = () => rej(new Error("ts-load"));
      document.head.append(s);
    });
    tsLoading.catch(() => { tsLoading = null; });
    return tsLoading;
  }
  const start = () => { if (started) return; started = true; loadTurnstile().catch(() => {}); };
  form.addEventListener("focusin", start);
  form.addEventListener("input", start);
  msg.addEventListener("input", () => { count.textContent = `${msg.value.length}/2000`; });

  async function waitForToken(ms) { const t0 = Date.now(); while (!token && Date.now() - t0 < ms) await new Promise(r => setTimeout(r, 150)); return token; }

  form.addEventListener("submit", async e => {
    e.preventDefault();
    if (busy) return;
    clearErrors();
    const bad = localCheck();
    const names = Object.keys(bad);
    if (names.length) {
      for (const n of names) fieldError(n, bad[n]);
      show("err", "Please fix the highlighted fields.");
      input(names[0])?.focus();
      return;
    }
    busy = true; send.disabled = true; send.textContent = "Sending…";
    try {
      await loadTurnstile();
      const t = await waitForToken(20000);
      if (!t) { show("err", "The human check has not finished. Please wait a moment and press Send again."); return; }
      const body = { turnstile: t, website: $("cf-website").value };
      for (const n of FIELDS) body[n] = input(n).value;
      let r, j = {};
      try {
        r = await fetch(`${API}/api/contact`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
        try { j = await r.json(); } catch {}
      } catch { show("err", "Could not reach the contact service. Please check your connection and try again, or use a GitHub issue."); return; }
      if (r.ok && j.ok) {
        form.reset(); count.textContent = "0/2000";
        for (const el of form.querySelectorAll(".cf-f, .cf-actions, .cf-ts")) el.hidden = true;
        show("ok", "Thank you, your message was sent. If you gave an email address, you may get a reply from the editors there. Please do not send the same message twice.");
        status.focus();
        return;
      }
      if (r.status === 400 && Array.isArray(j.fields)) {
        for (const n of j.fields) fieldError(n === "links" ? "message" : n, SERVER_TEXT[n] || "Please check this field.");
        show("err", "Please fix the highlighted fields."); const first = j.fields.map(n => n === "links" ? "message" : n).find(n => input(n)); if (first) input(first).focus();
        return;
      }
      show("err", NOTES[j.error] || "Something went wrong. Please try again, or use a GitHub issue.");
    } catch {
      show("err", "The human check could not be loaded. Disable any blocker for this page and try again, or use a GitHub issue.");
    } finally {
      // tokens are single-use: always get a fresh one for the next attempt
      token = ""; try { if (widgetId !== null) window.turnstile.reset(widgetId); } catch {}
      busy = false; send.disabled = false; send.textContent = "Send message";
    }
  });
})();
