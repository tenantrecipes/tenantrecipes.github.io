// Builds the side-by-side markdown report from the saved results (no network).
// Usage: node report.mjs [results-dir] > report.md
import fs from "fs"; import path from "path"; import { fileURLToPath, pathToFileURL } from "url"; import os from "os";
const here = path.dirname(fileURLToPath(import.meta.url));
const R = process.argv[2] || path.join(here, "results");
const rd = f => JSON.parse(fs.readFileSync(path.join(R, f), "utf8"));
const Q = JSON.parse(fs.readFileSync(path.join(here, "questions.json"), "utf8"));
const N = await import("../worker/src/backends.js");
// old sanitiser from the frozen baseline
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "trrep-")); fs.writeFileSync(path.join(tmp, "package.json"), '{"type":"module"}');
fs.copyFileSync(path.join(here, "baseline/backends.js"), path.join(tmp, "backends.js"));
const B = await import(pathToFileURL(path.join(tmp, "backends.js")));

const jobsB = Object.fromEntries(rd("jobs-baseline.json").map(j => [j.id, j]));
const jobsN = Object.fromEntries(rd("jobs-improved.json").map(j => [j.id, j]));
const resB = Object.fromEntries(rd("baseline.json").map(r => [r.id, r]));
const resN = Object.fromEntries(rd("improved.json").map(r => [r.id, r]));
const resA = Object.fromEntries(rd("ablation-llama8.json").map(r => [r.id, r]));
const short = u => u.replace("https://tenantrecipes.com/", "").replace(/\.html$/, "");
const goldOf = q => q.gold.map(g => g);

// ---- what a visitor sees, per configuration
function viewBaseline(q) {
  const j = jobsB[q.id]; if (!j) return null;
  if (j.gated) return { text: j.answer, sources: [], neurons: 0, ms: 0, words: 0, gated: true };
  const r = resB[q.id];
  const text = B.sanitizeAnswer(r.response || "");
  return { text, sources: [...new Set(j.sources)], neurons: r.usage?.neurons || 0, ms: r.ms, raw: r.response };
}
function viewNew(q, res) {
  const j = jobsN[q.id]; if (!j) return null;
  if (j.gated) return { text: j.answer, sources: [], neurons: 0, ms: 0, gated: true };
  const r = res[q.id]; if (!r) return null;
  const rep = N.parseReply(r.response, j.sources.length);
  const text = N.sanitizeAnswer(rep.text);
  const pick = N.chooseSources(rep, j.sources, text);
  return { text, sources: pick, neurons: r.usage?.neurons || 0, ms: r.ms, raw: r.response, none: rep.used && !rep.used.length };
}
const words = t => (t.match(/\S+/g) || []).length;
const hasMarkers = raw => /\[\d+(?:\s*[,;]\s*\d+)*\]/.test(raw || "");
const hasSteps = t => /^\s*1[.)]\s/m.test(t);
const cell = v => v ? v.text.replace(/\|/g, "\\|").replace(/\n+/g, "<br>") + (v.sources.length ? "<br><br>**Sources:**<br>" + v.sources.map(u => `• [${short(u)}](${u})`).join("<br>") : "") : "–";

const rows = [];
for (const q of Q) rows.push({ q, b: viewBaseline(q), n: viewNew(q, resN), a: viewNew(q, resA) });

const gold = q => q.gold.map(g => "https://tenantrecipes.com/" + g + ".html");
const goldShown = (q, v) => (!v || !q.gold.length) ? "–" : `${v.sources.filter(u => gold(q).includes(u)).length}/${gold(q).length}`;
const statsT = JSON.parse(fs.readFileSync(path.join(R, "retrieval-stats.json"), "utf8")).stat;

let md = `# Smarter chat: before/after report\n\nGenerated ${new Date().toISOString().slice(0, 10)} by \`chat/eval/report.mjs\` from the saved results in \`chat/eval/results/\`. All answers come from real Workers AI calls (REST, same models and prices as the binding) against a snapshot of the built site (\`dist\` of 3 Dec 2026, 479 pages). The live Worker was not touched.\n\n`;
md += `**Columns**\n- **Before** = the Worker as deployed 23 Nov: BM25 over 700-char chunks, 2,800-char context, old prompt, \`llama-3.1-8b-instruct-fp8-fast\`, 350 tokens, citations as "[1, 3]" in the text.\n- **After** = this branch: new retrieval + prompt + \`gemma-4-26b-a4b-it\` (thinking off), 6,000-char context, 450 tokens, sources listed below the answer.\n- **Ablation** (summary tables only) = new retrieval + prompt but the OLD model, to show what the model change adds on its own.\n\n`;
md += `## 1. Retrieval (11 questions with known good pages)\n\n| | Questions with a good page in context | Share of good pages found | MRR of first good page |\n|---|---|---|---|\n`;
for (const k of ["baseline", "improved"]) { const s = statsT[k]; md += `| ${k === "baseline" ? "Before" : "After"} | ${s.any}/${s.n} | ${(100 * s.hit / s.n).toFixed(0)} % | ${(s.rr / s.n).toFixed(2)} |\n`; }
md += `\nGold pages are my own judgement of which site pages answer each question (\`questions.json\`). The set is small (12 core questions + 2 edge cases), so treat the numbers as indicative, not statistics. Retrieval was tuned while looking at these questions, so some optimism is built in.\n\n`;

md += `## 2. Answer checks (automatic)\n\n| Q | Topic | Before: words | "[n]" in text | Steps | Good pages as sources | After: words | "[n]" in text | Steps | Good pages as sources | Ablation (old model): words | Steps |\n|---|---|---|---|---|---|---|---|---|---|---|---|\n`;
for (const { q, b, n, a } of rows) {
  const f = (v, raw) => v ? [v.gated ? "gated" : words(v.text), v.gated ? "–" : (hasMarkers(raw) ? "yes" : "no"), v.gated ? "–" : (hasSteps(v.text) ? "yes" : "no")] : ["–", "–", "–"];
  const fb = f(b, b?.raw), fn = f(n, n?.raw), fa = f(a, a?.raw);
  md += `| ${q.id} | ${q.topic} | ${fb[0]} | ${fb[1]} | ${fb[2]} | ${goldShown(q, b)} | ${fn[0]} | ${fn[1]} | ${fn[2]} | ${goldShown(q, n)} | ${fa[0]} | ${fa[2]} |\n`;
}
const sum = (arr, g) => arr.reduce((s, x) => s + (g(x) || 0), 0);
const ran = (k) => rows.filter(r => r[k] && !r[k].gated);
md += `\n"Good pages as sources" counts how many of my gold pages the answer lists as its sources. Before = every retrieved page; After = the pages the model says it used (it ends its reply with a hidden \`USED: 1,3\` line that the Worker strips).\n\n`;

md += `## 3. Cost and speed per answered question\n\n| | Answers that called the model | Neurons, mean | Neurons, max | Latency, mean |\n|---|---|---|---|---|\n`;
for (const [name, k] of [["Before (llama-3.1-8b, old prompt)", "b"], ["Ablation (llama-3.1-8b, new prompt)", "a"], ["After (gemma-4-26b, new prompt)", "n"]]) {
  const r = ran(k); md += `| ${name} | ${r.length} | ${(sum(r, x => x[k].neurons) / r.length).toFixed(1)} | ${Math.max(...r.map(x => x[k].neurons)).toFixed(1)} | ${(sum(r, x => x[k].ms) / r.length / 1000).toFixed(1)} s |\n`;
}
md += `\nNeurons are the \`usage.neurons\` value that Workers AI returns for each call. 10,000 neurons/day are free; the Worker stops itself at 8,000.\n\n`;


// ---- model comparison (measured on Workers AI) + capacity maths
const scr = n => { try { return rd(`screening-earlier-prompt/${n}.json`); } catch { return null; } };
const meanN = a => a && a.length ? sum(a, x => x.usage?.neurons) / a.length : null;
const meanMs = a => a && a.length ? sum(a, x => x.ms) / a.length / 1000 : null;
const fin = Object.values(resN).filter(x => x.usage), finA = Object.values(resA).filter(x => x.usage);
const big1 = rd("big-gptoss120.json"), big2 = rd("big-llama70.json");
const f1 = v => v == null ? "–" : v.toFixed(1);
const models = [
  ["`@cf/meta/llama-3.1-8b-instruct-fp8-fast` (live today)", "4119 / 34868", meanN(finA), meanMs(finA), `${finA.length} (new prompt)`, "Follows the format, but answers are short and pick up stray advice (a country-block tip in the device-code answer). Kept as the automatic fallback.", "Fallback"],
  ["`@cf/google/gemma-4-26b-a4b-it`, thinking off", "9091 / 27273", meanN(fin), meanMs(fin), `${fin.length} (final prompt)`, "Best answers: complete numbered steps, rollback and checks from the sources, honest about gaps, correct Swedish.", "**Chosen**"],
  ["`@cf/zai-org/glm-4.7-flash`, thinking off", "5500 / 36400", meanN(scr("glm47")), meanMs(scr("glm47")), "4 (earlier prompt)", "Cheap and fast, but one dense paragraph with no steps; ignores the format.", "Rejected"],
  ["`@cf/openai/gpt-oss-20b`, low reasoning", "18182 / 27273", meanN(scr("gptoss20")), meanMs(scr("gptoss20")), "4 (earlier prompt)", "Reasoning tokens make it 3x gemma's cost; answers run over the length limit and add UI steps not in the sources.", "Rejected"],
  ["`@cf/mistralai/mistral-small-3.1-24b-instruct`", "31876 / 50488", meanN(scr("mistral")), meanMs(scr("mistral")), "4 (earlier prompt)", "Reasonable, but 2.6x gemma's cost and mixes in off-topic advice.", "Rejected"],
  ["`@cf/meta/llama-4-scout-17b-16e-instruct`", "24545 / 77273", meanN(scr("scout")), meanMs(scr("scout")), "4 (earlier prompt)", "2x gemma's cost, slow (7 s), weaker structure.", "Rejected"],
  ["`@cf/openai/gpt-oss-120b`, low reasoning", "31818 / 68182", meanN(big1), meanMs(big1), "2 (earlier prompt)", "~100 neurons per answer; invents portal paths ('Conditions > Authentication flows > Yes') and writes 'source 4' in the text.", "Rejected"],
  ["`@cf/meta/llama-3.3-70b-instruct-fp8-fast`", "26668 / 204805", meanN(big2), meanMs(big2), "2 (earlier prompt)", "~67 neurons per answer, mixes English and Swedish; not clearly better than gemma.", "Rejected"],
  ["`@cf/qwen/qwen3-30b-a3b-fp8`", "4625 / 30475", null, null, "0", "**Deprecated on 2026-11-20: Workers AI answers HTTP 410**, although it is still in the pricing table.", "Unusable"],
];
md += `## 4. Model choice and cost\n\nPrice = neurons per million input / output tokens, from the Workers AI pricing page (read 5 Dec 2026). "Measured" = the \`usage.neurons\` that Workers AI reported for my test calls, so it includes real token counts. The models were screened on 4 questions (Q01, Q05, Q09, Q11) with an earlier wording of the prompt; the chosen model and the old one were then run on all questions with the final prompt. Models that need a paid billing method (kimi, glm-5.x, deepseek-v4, inkling) are excluded.\n\n| Model | Price in / out | Measured mean neurons / answer | Mean latency (s) | Calls | Quality notes | Verdict |\n|---|---|---|---|---|---|---|\n`;
for (const m of models) md += `| ${m[0]} | ${m[1]} | ${f1(m[2])} | ${f1(m[3])} | ${m[4]} | ${m[5]} | ${m[6]} |\n`;
const sysLen = N.SYSTEM.length, estT = Object.values(jobsN).filter(j => j.messages).map(j => Math.ceil(j.messages.reduce((n, m) => n + m.content.length, 0) / 3.5) + 20);
const estOld = Object.values(jobsB).filter(j => j.messages).map(j => Math.ceil(j.messages.reduce((n, m) => n + m.content.length, 0) / 3.5) + 20);
const resvOld = estOld.map(t => (t * 4119 + 350 * 34868) / 1e6); const avgOld = sum(resvOld, x => x) / resvOld.length;
const resv = estT.map(t => (t * 9091 + 450 * 27273) / 1e6);
const avgResv = sum(resv, x => x) / resv.length;
md += `\n### Capacity calculation for the chosen model (free allocation: 10,000 neurons/day, UTC day)\n\n- Worst-case **reservation per answer** (what the Worker's budget counter books before the call, no refund): estimated input tokens (characters / 3.5, which over-counts: real ratio was ~4.3 characters per token) x 9091 + 450 output tokens x 27273, per million. Over these questions: mean ${avgResv.toFixed(1)}, max ${Math.max(...resv).toFixed(1)} neurons.\n- Daily budget in \`wrangler.toml\`: **8,000** neurons (20 % margin under 10,000) -> about **${Math.floor(8000 / avgResv)} model answers per day** on the reservation basis, ${Math.floor(8000 / (sum(fin, x => x.usage.neurons) / fin.length))} on measured use (${(sum(fin, x => x.usage.neurons) / fin.length).toFixed(1)} neurons mean).\n- Repeated questions come from a 24 h cache and gated (off-topic) questions skip the model: both cost 0 neurons. Per IP 20/day and 6/minute are unchanged. The old setup (llama-3.1-8b, 2,800-char context, 350 tokens) booked ${avgOld.toFixed(1)} neurons per answer, i.e. ~${Math.floor(8000 / avgOld)} answers/day, so the 400/day cap bound first; the new setup is bound by the neuron budget (~${Math.floor(8000 / avgResv)}/day) instead. If you want ~400/day again, raise DAILY_NEURON_BUDGET to 9,000-9,500 (thinner margin) or make the Durable Object refund the unused part of each reservation (not done).\n- Cost: 0 kr as long as the account stays under 10,000 neurons/day. Above it, Workers AI calls fail on the Free plan; on Workers Paid they cost $0.011 per 1,000 neurons. Whether this account is on Free or Paid for Workers: **not verified** (the zones are on the Free plan).\n- Gemma 4 needs \`chat_template_kwargs.enable_thinking=false\`. Without it every call spent all tokens thinking and returned an empty answer (measured: 450 tokens used, \`finish=length\`, no text). This flag is not in the model page I read; I verified it only through the REST API, not through the \`env.AI\` binding.\n\n`;

md += `## 5. Side by side\n\n`;
for (const { q, b, n } of rows) {
  md += `### ${q.id} · ${q.topic}${q.lang === "sv" ? " · Swedish" : ""}\n**${q.q}**\n\n| Before | After |\n|---|---|\n| ${cell(b)} | ${cell(n)} |\n\n`;
  if (n && !n.gated && n.none) md += `_After: the model used no source, so none is listed (the Worker would offer the 2 closest pages as "Closest pages on the site")._\n\n`;
}

md += `## 6. Known weaknesses\n\n- **Latency:** gemma-4 needs ~5 s per answer (llama-3.1-8b: <1 s). The widget shows "Looking through Tenant Recipes…" meanwhile; the Worker timeout is 25 s.\n- **Gap sentence:** the model still sometimes ends with "Tenant Recipes does not cover …" for details that were simply not in the retrieved text (Q01, Q02, Q11). It is conservative rather than wrong, but can understate the site.\n- **Retrieval is keyword-based** (BM25 + stemming + a small Swedish glossary). Swedish questions only work for the glossary terms (Conditional Access, legacy authentication, block, device, licence, vulnerability, update and a few more). Real multilingual search needs embeddings + Vectorize (bge-m3 costs 1,075 neurons per million tokens) – not built.\n- **Question set:** 12 + 2 questions, one run each, judged by me (automatic checks + reading). No statistical claims.\n- **Source of the index:** a build of 3 Dec 2026. The live index must be rebuilt (\`build_index.py\`) and the Worker redeployed whenever the site changes.\n`;
process.stdout.write(md);
