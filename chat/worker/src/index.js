// Tenant Recipes site chat Worker — answers only from the site's own content.
// Defense layers (in order): origin allowlist -> kill switch -> body/length limits ->
// Turnstile-backed session token (bound to IP hash) -> burst limiter -> retrieval gate
// (no site match = no model call) -> answer cache -> strict budget reservation in a
// Durable Object (per-IP/day, per-session, global/day, neurons/day, USD/month) -> capped
// output tokens -> output sanitising. Questions are never logged or stored.
import INDEX from "./index.json";
import { createSearcher, gated } from "./retrieve.js";
import { NOT_FOUND, buildMessages, chooseSources, estimateCost, generate, parseReply, sanitizeAnswer } from "./backends.js";
export { Budget } from "./budget.js";

const enc = new TextEncoder();
const b64u = buf => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const { search } = createSearcher(INDEX);
const PAUSED = "The chat is paused for today (daily budget reached). Please try again tomorrow, or use the site search.";

function allowedOrigin(req, env) {
  const o = req.headers.get("Origin");
  const list = env.ALLOWED_ORIGINS.split(",").map(s => s.trim());
  return o && list.includes(o) ? o : null;
}
function hdrs(origin) {
  const h = { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", "x-content-type-options": "nosniff", vary: "Origin",
    "content-security-policy": "default-src 'none'; frame-ancestors 'none'", "referrer-policy": "no-referrer", "strict-transport-security": "max-age=63072000; includeSubDomains" };
  if (origin) Object.assign(h, { "access-control-allow-origin": origin, "access-control-allow-methods": "POST, GET, OPTIONS", "access-control-allow-headers": "content-type, authorization", "access-control-max-age": "600" });
  return h;
}
const json = (body, status, origin) => new Response(JSON.stringify(body), { status, headers: hdrs(origin) });
function ctEqualStr(a, b) {   // constant-time string compare (equal-length HMAC outputs)
  if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) return false;
  let d = 0; for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
}
async function hmac(env, data) {
  const key = await crypto.subtle.importKey("raw", enc.encode(env.SESSION_HMAC_KEY), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return b64u(await crypto.subtle.sign("HMAC", key, enc.encode(data)));
}
async function ipHash(req, env) {   // anonymous, rotates daily, never stored beyond the UTC day
  const ip = req.headers.get("CF-Connecting-IP") || "local";
  const day = new Date().toISOString().slice(0, 10);
  const d = await crypto.subtle.digest("SHA-256", enc.encode(`${env.SESSION_HMAC_KEY}|${day}|${ip}`));
  return b64u(d).slice(0, 16);
}
async function issueSession(env, ih) {
  const p = b64u(enc.encode(JSON.stringify({ sid: crypto.randomUUID(), ih, exp: Date.now() + +env.SESSION_TTL_S * 1000 })));
  return `${p}.${await hmac(env, p)}`;
}
async function readSession(env, token, ih) {
  if (typeof token !== "string" || token.length > 600) return null;
  const [p, sig] = token.split(".");
  if (!p || !sig || !ctEqualStr(await hmac(env, p), sig)) return null;
  try {
    const s = JSON.parse(atob(p.replace(/-/g, "+").replace(/_/g, "/")));
    return s.exp > Date.now() && s.ih === ih ? s : null;
  } catch { return null; }
}
async function readJson(req, env) {
  if (!(req.headers.get("content-type") || "").startsWith("application/json")) return { err: [415, "json-required"] };
  const len = +(req.headers.get("content-length") || 0);
  if (len > +env.MAX_BODY_BYTES) return { err: [413, "too-large"] };
  const txt = await req.text();
  if (enc.encode(txt).length > +env.MAX_BODY_BYTES) return { err: [413, "too-large"] };
  try { return { body: JSON.parse(txt) }; } catch { return { err: [400, "bad-json"] }; }
}
const limits = env => ({ perIp: +env.PER_IP_DAILY, perSession: +env.PER_SESSION_MAX, globalDaily: +env.GLOBAL_DAILY_MAX, dailyNeurons: +env.DAILY_NEURON_BUDGET, monthlyUsd: +env.MONTHLY_USD_CAP });
const budget = env => env.BUDGET.get(env.BUDGET.idFromName("global"));

async function verifyTurnstile(env, token, ip) {
  if (typeof token !== "string" || !token || token.length > 2048) return false;
  const form = new FormData();
  form.append("secret", env.TURNSTILE_SECRET);
  form.append("response", token);
  if (ip) form.append("remoteip", ip);
  let j;
  try { j = await (await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", { method: "POST", body: form })).json(); } catch { return false; }  // fail closed
  if (!j.success) return false;
  if (env.DEV === "1") return true;  // Turnstile test keys report a dummy hostname
  return env.ALLOWED_ORIGINS.split(",").some(o => new URL(o.trim()).hostname === j.hostname);
}

export default {
  async fetch(req, env, ctx) {
    try { return await handle(req, env, ctx); }
    catch (e) { console.error("internal error:", e?.message); return json({ error: "internal" }, 500, allowedOrigin(req, env)); }   // never a stack trace, never request data
  },
};

async function handle(req, env, ctx) {
    const url = new URL(req.url);
    if (!url.pathname.startsWith("/api/")) return new Response("Not found", { status: 404 });
    const origin = allowedOrigin(req, env);
    if (!origin) return json({ error: "forbidden-origin" }, 403, null);         // no open proxy
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: hdrs(origin) });
    const enabled = env.CHAT_ENABLED === "true";
    if (typeof env.SESSION_HMAC_KEY !== "string" || env.SESSION_HMAC_KEY.length < 32) { console.error("config error: SESSION_HMAC_KEY missing or shorter than 32 chars"); return json({ error: "internal" }, 500, origin); }

    if (url.pathname === "/api/status" && req.method === "GET")
      return json({ open: enabled }, 200, origin);

    if (!enabled) return json({ error: "paused", message: PAUSED }, 503, origin);   // global kill switch
    const ih = await ipHash(req, env);

    if (url.pathname === "/api/session" && req.method === "POST") {
      const { body, err } = await readJson(req, env);
      if (err) return json({ error: err[1] }, err[0], origin);
      if (env.BURST) { const { success } = await env.BURST.limit({ key: `s:${ih}` }); if (!success) return json({ error: "slow-down" }, 429, origin); }
      const ok = await verifyTurnstile(env, body.turnstile, req.headers.get("CF-Connecting-IP"));
      if (!ok) return json({ error: "turnstile-failed" }, 401, origin);
      return json({ session: await issueSession(env, ih), ttl: +env.SESSION_TTL_S, maxQuestions: +env.PER_SESSION_MAX }, 200, origin);
    }

    if (url.pathname === "/api/chat" && req.method === "POST") {
      const { body, err } = await readJson(req, env);
      if (err) return json({ error: err[1] }, err[0], origin);
      const q = typeof body.q === "string" ? body.q.replace(/\s+/g, " ").trim() : "";
      if (q.length < 3) return json({ error: "empty" }, 400, origin);
      if (q.length > +env.MAX_INPUT_CHARS) return json({ error: "too-long", max: +env.MAX_INPUT_CHARS }, 400, origin);
      const sess = await readSession(env, (req.headers.get("authorization") || "").replace(/^Bearer /, ""), ih);
      if (!sess) return json({ error: "session-required" }, 401, origin);
      if (env.BURST) { const { success } = await env.BURST.limit({ key: `c:${ih}` }); if (!success) return json({ error: "slow-down" }, 429, origin); }

      const deny = r => r.code === "paused" ? json({ error: "paused", message: PAUSED }, 503, origin) : json({ error: "limit", why: r.why, message: r.why === "per-session" ? "This chat session has reached its question limit. Reload the page later to start a new one." : "You've reached today's question limit. Please try again tomorrow." }, 429, origin);
      const base = { ipHash: ih, sid: sess.sid, limits: limits(env) };

      const found = search(q);
      const lang = found.lang;
      const nf = NOT_FOUND[lang] || NOT_FOUND.en;
      if (gated(found, +(env.MIN_COVERAGE || 0.3))) {   // off-topic / not on the site: no model call at all
        const r = await budget(env).reserve({ ...base, neurons: 0, usd: 0, free: true });
        if (!r.ok) return deny(r);
        return json({ answer: nf, sources: [], cached: false }, 200, origin);
      }

      // cache v2: key = normalised question (+ language); repeats cost nothing
      const norm = q.toLowerCase().replace(/[^a-z0-9åäö ]/g, "").slice(0, 300);
      const ck = new Request(`https://chat-cache.invalid/v2/${lang}/${b64u(await crypto.subtle.digest("SHA-256", enc.encode(norm)))}`);
      const cache = caches.default;
      const hit = await cache.match(ck);
      if (hit) {
        const r = await budget(env).reserve({ ...base, neurons: 0, usd: 0, free: true });
        if (!r.ok) return deny(r);
        return json({ ...(await hit.json()), cached: true }, 200, origin);
      }

      const { messages: msgs, used: ctxHits } = buildMessages(q, found.hits, +env.MAX_CONTEXT_CHARS, { lang, weak: found.coverage < 0.55 });
      const cost = estimateCost(env, msgs);       // worst case, reserved up-front
      const r = await budget(env).reserve({ ...base, ...cost, free: false });
      if (!r.ok) return deny(r);
      let reply;
      try {
        reply = parseReply(await Promise.race([generate(env, msgs, ctxHits), new Promise((_, rej) => setTimeout(() => rej(new Error("timeout")), 25000))]), ctxHits.length);
      } catch (e) {
        return json({ error: "upstream", message: "The assistant is unavailable right now. Please use the site search." }, 502, origin);
      }
      const answer = sanitizeAnswer(reply.text) || nf;
      // Sources shown under the answer = the pages the model says it used (fallback: the 3 best pages).
      // "USED: none" -> no sources, but offer the 2 closest pages as "related".
      const pick = chooseSources(reply, ctxHits, answer);
      const card = h => ({ title: h.title, url: h.url, kind: h.kind });
      const payload = answer === nf ? { answer, sources: [] } : { answer, sources: pick.map(card), ...(reply.used && !reply.used.length ? { related: ctxHits.slice(0, 2).map(card) } : {}) };
      ctx.waitUntil(cache.put(ck, new Response(JSON.stringify(payload), { headers: { "cache-control": "max-age=86400", "content-type": "application/json" } })));
      return json({ ...payload, cached: false }, 200, origin);
    }
    return json({ error: "not-found" }, 404, origin);
}
