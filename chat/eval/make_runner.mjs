// Writes the JavaScript body that the Cloudflare MCP "execute" tool runs (cloudflare.request -> Workers AI REST).
// This is how the evaluation reaches real Workers AI models without touching the live Worker.
// Usage: node make_runner.mjs <jobs.json> <runner.js> [--only Q01,Q02] [--model <override id>]
import fs from "fs";
const [jobsPath, outPath] = process.argv.slice(2);
const flag = k => { const i = process.argv.indexOf("--" + k); return i > 0 ? process.argv[i + 1] : null; };
let jobs = JSON.parse(fs.readFileSync(jobsPath, "utf8")).filter(j => !j.gated);
if (flag("only")) jobs = jobs.filter(j => flag("only").split(",").includes(j.id));
if (flag("model")) jobs = jobs.map(j => ({ ...j, model: flag("model") }));
if (flag("max-tokens")) jobs = jobs.map(j => ({ ...j, max_tokens: +flag("max-tokens") }));
const extra = flag("extra") ? JSON.parse(flag("extra")) : {};
const slim = jobs.map(({ id, model, messages, max_tokens, temperature, extra: je }) => ({ id, model, messages, max_tokens, temperature, extra: flag('extra') ? extra : (flag('model') ? {} : (je || {})) }));
fs.writeFileSync(outPath, `async () => {
  const jobs = ${JSON.stringify(slim)};
  const out = [];
  for (const j of jobs) {
    const t0 = Date.now();
    try {
      const r = await cloudflare.request({ method: "POST", path: \`/accounts/\${accountId}/ai/run/\${j.model}\`, body: { messages: j.messages, max_tokens: j.max_tokens, temperature: j.temperature, ...j.extra } });
      const res = r && r.result !== undefined ? r.result : r;
      out.push({ id: j.id, model: j.model, ms: Date.now() - t0, response: res.response ?? res.choices?.[0]?.message?.content ?? null, usage: res.usage ?? null, finish: res.choices?.[0]?.finish_reason ?? null, reasoning_chars: (res.choices?.[0]?.message?.reasoning_content || res.choices?.[0]?.message?.reasoning || '').length, keys: res.choices?.[0]?.message ? Object.keys(res.choices[0].message) : Object.keys(res) });
    } catch (e) { out.push({ id: j.id, model: j.model, ms: Date.now() - t0, error: String(e && e.message || e).slice(0, 400) }); }
  }
  return out;
}`);
console.log("wrote", outPath, slim.length, "jobs");
