// Builds the evaluation jobs for the fixed question set, for two configurations:
//   baseline = the Worker as deployed on 2026-11-23 (old BM25 + old prompt + llama-3.1-8b-fp8-fast, 2,800-char context, 350 tokens)
//   improved = this branch (retrieve.js v2 + new prompt + chosen model)
// No network. Output: <out>/jobs-*.json (messages to send to Workers AI) and <out>/retrieval-*.json.
// Usage: node prepare.mjs --base-index <index-v1.json> --new-index <index-v2.json> --out <dir> [--model <id>] [--new-ctx 6000] [--new-tokens 450]
import fs from "fs"; import os from "os"; import path from "path"; import { fileURLToPath, pathToFileURL } from "url";
const here = path.dirname(fileURLToPath(import.meta.url));
const arg = (k, d) => { const i = process.argv.indexOf("--" + k); return i > 0 ? process.argv[i + 1] : d; };
const out = arg("out", path.join(here, "out")); fs.mkdirSync(out, { recursive: true });
const MODEL_BASE = "@cf/meta/llama-3.1-8b-instruct-fp8-fast";
const MODEL_NEW = arg("model", "@cf/google/gemma-4-26b-a4b-it");
const questions = JSON.parse(fs.readFileSync(path.join(here, "questions.json"), "utf8"));

// baseline modules need a JSON import attribute under plain Node
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "trbase-"));
fs.writeFileSync(path.join(tmp, "package.json"), '{"type":"module"}');
fs.copyFileSync(arg("base-index"), path.join(tmp, "index.json"));
fs.writeFileSync(path.join(tmp, "retrieve.js"), fs.readFileSync(path.join(here, "baseline/retrieve.js"), "utf8").replace('"./index.json";', '"./index.json" with { type: "json" };'));
fs.copyFileSync(path.join(here, "baseline/backends.js"), path.join(tmp, "backends.js"));
const B = { ...(await import(pathToFileURL(path.join(tmp, "retrieve.js")))), ...(await import(pathToFileURL(path.join(tmp, "backends.js")))) };

const { createSearcher, gated } = await import("../worker/src/retrieve.js");
const N = await import("../worker/src/backends.js");
const newIndex = JSON.parse(fs.readFileSync(arg("new-index"), "utf8"));
const { search } = createSearcher(newIndex);

const jobsB = [], jobsN = [], retB = {}, retN = {};
for (const q of questions) {
  // ---- baseline (replicates worker/src/index.js of the deployed version)
  const hb = B.search(q.q);
  retB[q.id] = hb.map(h => h.url);
  if (!hb.length) jobsB.push({ id: q.id, gated: true, answer: "I can't find that on Tenant Recipes. Try the site search, or rephrase with a product or feature name.", sources: [] });
  else jobsB.push({ id: q.id, model: MODEL_BASE, max_tokens: 350, temperature: 0.2, messages: B.buildMessages(q.q, hb, 2800), sources: hb.map(h => h.url) });
  // ---- improved
  const f = search(q.q);
  retN[q.id] = f.hits.map(h => h.url);
  const gate = gated(f, 0.3);
  if (gate) jobsN.push({ id: q.id, gated: true, lang: f.lang, coverage: f.coverage, answer: N.NOT_FOUND[f.lang] || N.NOT_FOUND.en, sources: [] });
  else {
    const { messages, used } = N.buildMessages(q.q, f.hits, +arg("new-ctx", 6000), { lang: f.lang, weak: f.coverage < 0.55 });
    jobsN.push({ id: q.id, model: MODEL_NEW, max_tokens: +arg("new-tokens", 450), temperature: 0.1, extra: MODEL_NEW.includes("gemma-4") ? { chat_template_kwargs: { enable_thinking: false } } : {}, lang: f.lang, coverage: f.coverage, messages, sources: used.map(h => h.url), cards: used.map(h => ({ title: h.title, url: h.url, kind: h.kind })) });
  }
}
fs.writeFileSync(path.join(out, "jobs-baseline.json"), JSON.stringify(jobsB, null, 1));
fs.writeFileSync(path.join(out, "jobs-improved.json"), JSON.stringify(jobsN, null, 1));
// retrieval quality vs the gold pages
const gold = Object.fromEntries(questions.map(q => [q.id, q.gold.map(g => "https://tenantrecipes.com/" + g + ".html")]));
const rows = []; const stat = { baseline: { hit: 0, rr: 0, n: 0, any: 0 }, improved: { hit: 0, rr: 0, n: 0, any: 0 } };
for (const q of questions) {
  if (!q.gold.length) continue;
  for (const [name, ret] of [["baseline", retB], ["improved", retN]]) {
    const urls = [...new Set(ret[q.id])]; const g = gold[q.id];
    const pos = urls.findIndex(u => g.includes(u));
    const hits = g.filter(u => urls.includes(u)).length;
    stat[name].n++; stat[name].any += pos >= 0 ? 1 : 0; stat[name].hit += hits / g.length; stat[name].rr += pos >= 0 ? 1 / (pos + 1) : 0;
  }
}
fs.writeFileSync(path.join(out, "retrieval-stats.json"), JSON.stringify({ stat, retB, retN }, null, 1));
for (const k of ["baseline", "improved"]) { const s = stat[k]; console.log(k, `answerable=${s.n} any-gold-in-context=${s.any}/${s.n} gold-recall=${(s.hit / s.n).toFixed(2)} MRR=${(s.rr / s.n).toFixed(2)}`); }
console.log("gated baseline:", jobsB.filter(j => j.gated).map(j => j.id).join(","), "| gated improved:", jobsN.filter(j => j.gated).map(j => j.id).join(","));
