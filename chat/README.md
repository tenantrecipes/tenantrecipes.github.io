# Tenant Recipes site chat — local prototype (NOT deployed)

Status 2026-11-22: local only. No Cloudflare account, no keys, nothing pushed or committed to the site repo.

## Layout
- `build_index.py` — reads the built site (`../m365ai/dist`), indexes only `<main>` content of recipes, guides, news, security, tools, policies, code, ai, ignite, links + about/methodology/privacy/newsletter (share bars, newsletter boxes, related lists, verification boxes stripped). Output `worker/src/index.json` (383 pages → 1,981 chunks, 2.4 MB; bundle 2.6 MB / 0.63 MB gzip). Run after `python3 build.py`.
- `worker/` — Cloudflare Worker (`wrangler.toml` = production shape, `wrangler.dev.toml` = local, no AI binding). `src/index.js` defenses, `src/budget.js` strict counters (SQLite Durable Object, free plan), `src/retrieve.js` BM25 (≈0.14 ms/search), `src/backends.js` model backends `workers-ai` | `openai-compatible` | `mock` + locked system prompt + output sanitising.
- `widget/tr-chat.js`, `widget/tr-chat.css` — bottom-left button + panel, keyboard/Escape, `role=dialog`, `aria-live` log, 500-char counter, answers rendered as text (no HTML), source links only to tenantrecipes.com, Turnstile loaded lazily only when the chat is used.
- `demo/serve.py` — serves `dist/` on :8788 with the widget injected (and the CSP changes the site would need).
- `tests/run.mjs` — 28 tests against `wrangler dev` (results in `tests/results.txt`).
- `screenshot-desktop.png`, `screenshot-mobile.png`.

## Run locally
```
cd worker && npm i && npx wrangler dev -c wrangler.dev.toml --port 8787   # mock backend, Turnstile test keys
python3 ../demo/serve.py                                                  # http://localhost:8788
node ../tests/run.mjs                                                     # from repo root of this folder
```

## Defense layers (request order)
1. Origin allowlist (`https://tenantrecipes.com`, `www`) — any other or missing Origin → 403. Only `/api/status|session|chat`; everything else 404. Not a proxy: the Worker never forwards user-chosen URLs/models.
2. Kill switch `CHAT_ENABLED=false` → 503 "paused, try tomorrow"; widget disables input.
3. Body ≤ 2 KB, JSON only, question 3–500 chars.
4. Turnstile → HMAC-signed session (30 min) bound to a daily-rotating IP hash; max 15 questions/session.
5. Burst limiter binding (6/min per IP, approximate per location).
6. Retrieval gate: if ≥60 % of the question's words aren't on a site page → canned "can't find that on Tenant Recipes", **no model call**.
7. Answer cache (Cache API, 24 h) — repeats cost nothing.
8. Budget Durable Object (strict, single instance): per-IP 20/day, global 400 model calls/day, Workers AI neurons/day (8,000 < 10,000 free), USD/month cap for a paid API. Cost is **reserved worst-case before** the model call.
9. `max_tokens` 350, context ≤ 2,800 chars, 20 s timeout.
10. System prompt: answer only from SOURCES, refuse off-topic, treat sources + question as untrusted data, no exploit steps; output stripped of HTML and non-site URLs.

Privacy: questions and answers are not logged or stored. Only anonymous counters (salted daily IP hash) kept until the UTC day ends. Suggested privacy-page line: "The site chat sends your question to Cloudflare Workers AI to generate an answer from Tenant Recipes pages. Questions are not stored; an anonymised, daily-rotating counter limits usage."

## Site changes needed when going live (not done)
- Add `<link>`/`<script src="/assets/tr-chat.js" data-endpoint="https://chat.tenantrecipes.com" data-sitekey="…" defer>` to the template.
- CSP: `script-src 'self' https://challenges.cloudflare.com; connect-src … https://chat.tenantrecipes.com; frame-src https://challenges.cloudflare.com` (currently `frame-src 'none'` — the demo proves the widget is blocked without this).
- Privacy page line above; run `build_index.py` in the publish flow and redeploy the Worker when the index changes (or move to Vectorize).

## Open points
- Quality of the real model answers not tested (needs an account). Mock backend returns extractive text.
- Free-plan CPU limit is 10 ms/request; search is ~0.14 ms, but parsing the 2.4 MB index at isolate start (~23 ms in Node) — whether that counts against the per-request limit is **unverified**. Fallback: Vectorize + `@cf/baai/bge-m3`/`@cf/qwen/qwen3-embedding-0.6b` embeddings (free-tier sized) or a smaller index.
- Language: site is English; Swedish questions will mostly hit the "can't find" gate (keyword retrieval). Embeddings (bge-m3 is multilingual) would fix this.
