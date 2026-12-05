# Tenant Recipes site chat

> **Branch `draft/smarter-chat` (5 Dec 2026): smarter answers, not deployed.** See [`eval/REPORT.md`](eval/REPORT.md) for the before/after comparison.
>
> What changed vs the Worker live since 23 Nov (`tr-site-chat`):
> - **Index v2** (`build_index.py`): chunks follow the page's headings (~900 chars), every chunk keeps page title, URL, kind and section; a summary chunk per page; boilerplate removed; stemming shared with the Worker (`worker/src/text.js`, parity test).
> - **Retrieval v2** (`worker/src/retrieve.js`): BM25 + local rerank (phrase, title and heading match, question intent, hub pages lower), best 4 pages with up to 3 chunks each, line-level trimming to the lines that carry the question's words, Swedish questions translated through a small glossary, idf-weighted coverage gate (replaces the 60 % word rule).
> - **Prompt + answer format** (`worker/src/backends.js`): grounded-only, honest about gaps, steps for how-to, answers in the question's language, no URLs or "[1]" in the text. The model ends with `USED: 1,3`; the Worker strips it and returns only those pages as `sources` (`related` when none).
> - **Model:** `@cf/google/gemma-4-26b-a4b-it` with thinking off; automatic fallback to `llama-3.1-8b-instruct-fp8-fast` on error or empty reply. Context 6,000 chars, 450 tokens. Limits unchanged (6/min, 20/day per IP, 400/day, 8,000 neurons/day).
> - **Widget** (`../assets/tr-chat.js/.css`): answers render numbered steps, bullets, bold and code (DOM nodes, no HTML injection); sources are a card list with clickable links and a type tag. Screenshots: `eval/ui/`.
> - Cache key bumped to v2 (old cached answers are not reused).
>
> Files most likely to conflict with `draft/contact-form` (same Worker): `chat/worker/src/index.js`, `chat/worker/wrangler.toml` (+ `wrangler.dev.toml`), `chat/tests/run.mjs`, `chat/README.md`, and `assets/tr-chat.js/.css` if the form touches the widget. `retrieve.js`, `text.js`, `backends.js` and `build_index.py` are only touched here.
>
> Evaluate again: `python3 build_index.py --dist <built dist> --out worker/src/index.json`, then `node eval/prepare.mjs …`, run the jobs through `node eval/make_runner.mjs` + the Cloudflare MCP `execute` tool (or `wrangler dev --remote`), then `node eval/report.mjs > eval/REPORT.md`. Tests: `cd worker && node ../tests/run.mjs` (47 checks, mock backend).
>
> The sections below describe the original design; where they disagree with the list above, the list wins.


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
