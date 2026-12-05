// Retrieval v2: BM25F-style first pass over a prebuilt inverted index (title x3 / heading x2 are
// baked into tf by build_index.py), then a cheap local rerank (phrase, title and heading match),
// grouping by page, and an idf-weighted coverage score used as an off-topic gate.
// Pure functions: the Worker passes in the parsed index (tests pass one read from disk).
import { norm, tokens, queryTerms, STOP } from "./text.js";

const KIND_URL = "https://tenantrecipes.com/";
const REF_HEADING = /^(sources?|official references?|related|references?|context)$/i;
const HOWTO = /^(how|hur)\b|\b(steps?|configure|set up|setup|enable|disable|block|restrict|require|assign|stop|avoid|prevent|move)\b/i;
const WHATSNEW = /\b(what changed|what's new|announc|retire|retirement|generally available|\bga\b|preview|roadmap|cve-\d|exploited|kev|vulnerab|nyhet|sarbarhet)/i;
const ALIASES = { ca: ["conditional", "access"], mfa: ["multifactor"], pim: ["privileg", "identity", "management"], sso: ["single", "sign-on"] };

// Off-topic gate: not enough of the question's words (idf-weighted) on the best page. Short questions need more.
export const gated = (found, minCoverage = 0.3) => !found.hits.length || found.coverage < minCoverage || (found.nTerms <= 3 && found.coverage < 0.5);

export function createSearcher(INDEX) {
  const N = INDEX.n, avg = INDEX.avgdl, k1 = 1.2, b = 0.75;
  const common = new Set(INDEX.common || []);
  const idfOf = df => Math.log(1 + (N - df + 0.5) / (df + 0.5));
  const unknownIdf = Math.log(1 + N);
  const docChunks = INDEX.docs.map(() => []);
  INDEX.chunks.forEach((c, i) => docChunks[c.d].push(i));

  function search(q, { maxDocs = 4, perDoc = 3, candidates = 40 } = {}) {
    const { terms: rawTerms, lang, strict } = queryTerms(q);
    const terms = [...rawTerms];
    for (const t of rawTerms) if (ALIASES[t]) for (const a of ALIASES[t]) if (!terms.includes(a)) terms.push(a);
    const score = new Map();
    for (const t of terms) {
      const p = INDEX.post[t];
      if (!p) continue;
      const idf = idfOf(p.length);
      for (const [id, tf] of p) {
        const dl = INDEX.dl[id];
        score.set(id, (score.get(id) || 0) + idf * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * dl / avg)));
      }
    }
    const top = [...score.entries()].sort((a, c) => c[1] - a[1]).slice(0, candidates);
    if (!top.length) return { hits: [], coverage: 0, nTerms: 0, lang, terms };
    const maxBm = top[0][1];

    // rerank features
    const words = (norm(q).match(/[a-z0-9][a-z0-9\-]+/g) || []).filter(w => !STOP.has(w));
    const bigrams = [];
    for (let i = 0; i + 1 < words.length; i++) bigrams.push(words[i] + " " + words[i + 1]);
    const howto = HOWTO.test(q) && !WHATSNEW.test(q), whatsnew = WHATSNEW.test(q);
    const kindW = k => howto ? ({ Recipe: 1.12, Guide: 1.1, "Code snippet": 1.05, Tool: 1.03, News: 0.93 }[k] || 1) : whatsnew ? ({ News: 1.1, "Security entry": 1.1, Ignite: 1.05 }[k] || 1) : 1;
    const qset = new Set(rawTerms.filter(t => !strict || strict.has(t) || INDEX.post[t]));
    const feat = (id, s) => {
      const c = INDEX.chunks[id], d = INDEX.docs[c.d];
      const text = norm(c.x), tt = new Set(tokens(d.t)), ht = new Set(tokens(c.h || ""));
      let ph = 0; for (const g of bigrams) if (text.includes(g) || norm(d.t).includes(g)) ph++;
      const tc = qset.size ? [...qset].filter(t => tt.has(t)).length / qset.size : 0;
      const hc = qset.size ? [...qset].filter(t => ht.has(t)).length / qset.size : 0;
      const f = (REF_HEADING.test(c.h || "") ? 0.6 : 1) * s / maxBm + 0.12 * Math.min(3, ph) + 0.25 * tc + 0.1 * hc;
      return { id, doc: c.d, final: (d.hub ? f * 0.75 : f) * kindW(d.k), bm25: s };
    };
    const scored = top.map(([id, s]) => feat(id, s));

    // group by page: page score = best chunk + 0.35 x second-best chunk
    const byDoc = new Map();
    for (const s of scored) { if (!byDoc.has(s.doc)) byDoc.set(s.doc, []); byDoc.get(s.doc).push(s); }
    const docsRanked = [...byDoc.entries()].map(([doc, cs]) => {
      cs.sort((a, c) => c.final - a.final);
      return { doc, cs, score: cs[0].final + 0.35 * (cs[1]?.final || 0) };
    }).sort((a, c) => c.score - a.score);
    const best = docsRanked[0].score;
    const picked = docsRanked.filter(d => d.score >= 0.4 * best).slice(0, maxDocs);
    // for the chosen pages, look at ALL their chunks that match (not only the global top 40)
    for (const d of picked) {
      const all = docChunks[d.doc].filter(id => score.has(id)).map(id => feat(id, score.get(id)));
      d.cs = all.sort((a, c) => c.final - a.final);
    }

    // coverage of the query vocabulary by the best page (its picked chunks + title), idf-weighted
    const vocab = new Set(); const bd = picked[0];
    for (const c of bd.cs.slice(0, perDoc)) { const ch = INDEX.chunks[c.id]; for (const t of tokens(ch.x + " " + (ch.h || ""))) vocab.add(t); }
    for (const t of tokens(INDEX.docs[bd.doc].t)) vocab.add(t);
    let have = 0, all = 0;
    for (const t of qset) {
      if (common.has(t)) continue;
      const p = INDEX.post[t]; const w = p ? idfOf(p.length) : unknownIdf;
      all += w; if (vocab.has(t)) have += w;
    }
    const coverage = all ? have / all : 0;
    const matched = have;  // idf mass of query words found on the best page: a few common words give little

    // Keep only the lines of a chunk that carry query terms (idf-weighted), so a long chunk does not drag
    // in neighbouring advice that belongs to another situation (e.g. a country-block tip in a device-code answer).
    const idfq = new Map(); for (const t of qset) { const p = INDEX.post[t]; idfq.set(t, p ? idfOf(p.length) : 0); }
    const compress = text => {
      const lines = text.split("\n");
      if (lines.length < 3) return text;
      const sc = lines.map(l => { const lt = new Set(tokens(l)); let w = 0; for (const [t, i] of idfq) if (lt.has(t)) w += i; return w; });
      const mx = Math.max(...sc); if (mx <= 0) return text;
      const keep = lines.map((l, i) => sc[i] >= (lines.length >= 4 ? 0.6 : 0.4) * mx);
      return lines.filter((l, i) => keep[i]).join("\n");
    };
    const hits = picked.map(d => {
      const doc = INDEX.docs[d.doc];
      const cs = d.cs.filter((c, i) => i < perDoc && c.final >= 0.45 * d.cs[0].final).sort((a, c) => a.id - c.id);
      return { url: KIND_URL + doc.u, title: doc.t, kind: doc.k, verified: doc.v || "", score: +d.score.toFixed(3), chunks: cs.map(c => ({ h: INDEX.chunks[c.id].h || "", x: compress(INDEX.chunks[c.id].x) })) };
    });
    return { hits, coverage: +coverage.toFixed(3), matched: +matched.toFixed(2), nTerms: [...qset].filter(t => !common.has(t)).length, lang, terms };
  }
  return { search };
}
