// BM25 over a prebuilt inverted index (built by ../build_index.py). Only touches postings
// for the query terms, so CPU stays in the low milliseconds.
import INDEX from "./index.json";

const STOP = new Set("a an and are as at be by for from has have how i in is it its of on or that the this to was what when where which who why will with you your can do does not no yes if then than into about use using".split(" "));
export function tokens(s) {
  return (s.toLowerCase().match(/[a-z0-9][a-z0-9.\-]{1,30}/g) || []).filter(t => !STOP.has(t) && !t.endsWith("."));
}

export function search(q, { k = 4, maxPerUrl = 2, minScore = 3.0, minCoverage = 0.6 } = {}) {
  const terms = [...new Set(tokens(q))].slice(0, 20);
  const N = INDEX.n, avg = INDEX.avgdl, k1 = 1.2, b = 0.75;
  const score = new Map(), cover = new Map();
  for (const t of terms) {
    const p = INDEX.post[t];
    if (!p) continue;
    const idf = Math.log(1 + (N - p.length + 0.5) / (p.length + 0.5));
    for (const [id, tf] of p) {
      const dl = INDEX.dl[id];
      cover.set(id, (cover.get(id) || 0) + 1);
      score.set(id, (score.get(id) || 0) + idf * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * dl / avg)));
    }
  }
  const ranked = [...score.entries()].sort((a, b) => b[1] - a[1]);
  const out = [], perUrl = {};
  for (const [id, s] of ranked) {
    if (s < minScore || out.length >= k) break;
    if (cover.get(id) / terms.length < minCoverage) continue;   // most query words must be on the page: off-topic gate
    const c = INDEX.chunks[id];
    if ((perUrl[c.u] = (perUrl[c.u] || 0) + 1) > maxPerUrl) continue;
    out.push({ id, score: +s.toFixed(2), url: c.u, title: c.t, text: c.x });
  }
  return out;
}
