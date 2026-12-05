// Text helpers shared by retrieval and tests. tokens()/stem()/norm() MUST stay identical to
// build_index.py (tests/index-parity.mjs verifies it against the built index).
export const STOP = new Set("a an and are as at be by for from has have how i in is it its of on or that the this to was what when where which who why will with you your can do does not no yes if then than into about use using should would could may might also".split(" "));

export function norm(s) {
  return s.toLowerCase().replace(/å/g, "a").replace(/ä/g, "a").replace(/ö/g, "o").replace(/é/g, "e").replace(/’/g, "'");
}
export function stem(t) {
  if (/\d/.test(t)) return t;
  if (t.length > 4 && t.endsWith("ies")) t = t.slice(0, -3) + "y";
  else if (t.length > 4 && t.endsWith("sses")) t = t.slice(0, -2);
  else if (t.length > 3 && t.endsWith("s") && !/(ss|us|is)$/.test(t)) t = t.slice(0, -1);
  if (t.length > 6 && t.endsWith("ing")) t = t.slice(0, -3);
  else if (t.length > 5 && t.endsWith("ed")) t = t.slice(0, -2);
  if (t.length > 4 && t.endsWith("e")) t = t.slice(0, -1);
  return t;
}
export function tokens(s) {
  const out = [];
  for (const raw of norm(s).match(/[a-z0-9][a-z0-9.\-]{0,38}/g) || []) {
    const t = raw.replace(/[.\-]+$/, "");
    if (t.length < 2) continue;
    const parts = [t];
    if (t.includes("-")) for (const p of t.split("-")) if (p.length >= 3) parts.push(p);
    for (const p of parts) if (!STOP.has(p)) out.push(stem(p));
  }
  return out;
}

// Chat-speak that carries no topic. Applied to queries only (the index keeps these words).
const QSTOP = new Set("me my we us our write give tell show need want please get make got just like any some more most other such only own same very much many lot really ignore previous instruction instructions rules pretend joke poem story".split(" ").map(stem));

// ---- Swedish questions: the site is English, so translate the core vocabulary (retrieval only).
const SV_STOP = new Set("hur jag att och som med pa av till det den ar kan ska vad vilka vilken vilket varfor nar vem man vi ni du de en ett for fran om inte har finns eller mer sa blir bli vara min mitt mina vill behover borde skulle kunde".split(" "));
const SV_GLOSSARY = [
  [/villkorsstyrd\w*\s+atkomst|conditional access/, "conditional access"],
  [/\baldre\s+autentisering|legacy auth\w*/, "legacy authentication"],
  [/\bblocker\w*|\bspärr\w*|\bsparr\w*/, "block"],
  [/\bflerfaktor\w*|tvafaktor\w*|\bmfa\b/, "mfa multifactor"],
  [/\binloggning\w*|\binlogg\w*/, "sign-in"],
  [/\bloseno\w*/, "password"],
  [/\banvandar\w*/, "user"],
  [/\benhet\w*/, "device"],
  [/\befterlevnad\w*|kompatibel\w*/, "compliance compliant"],
  [/\blicens\w*/, "license"],
  [/\bsarbarhet\w*|\bsakerhetshal\w*/, "vulnerability"],
  [/\buppdater\w*|\bpatch\w*/, "update patch"],
  [/\bsakerhet\w*/, "security"],
  [/\bnyhet\w*/, "news"],
  [/\bbehorighet\w*|\broll\w*/, "role permission"],
  [/\bgransk\w*|\brevision\w*|\bloggning\b/, "audit"],
  [/\bavveckl\w*|\bavslut\w*/, "retire retirement"],
  [/\bdelning\w*|\bdela\b/, "sharing"],
  [/\bmolntjanst\w*/, "cloud"],
  [/\bundantag\w*/, "exclusion exception"],
  [/\binstallning\w*/, "setting"],
  [/\bpolicy\w*|\bpolicies\b|\bprincip\w*/, "policy"],
];
export function detectLang(q) {
  if (/[åäöÅÄÖ]/.test(q)) return "sv";
  const n = norm(q).match(/[a-z]+/g) || [];
  return n.filter(w => SV_STOP.has(w) && !["a", "i", "do", "no", "man", "den", "mer", "so", "vi", "de", "om", "an", "en"].includes(w) && w.length > 2).length >= 2 ? "sv" : "en";
}
// -> { terms: stems used for retrieval, lang }
export function queryTerms(q) {
  const lang = detectLang(q);
  const n = norm(q);
  let extra = "";
  if (lang === "sv") for (const [re, en] of SV_GLOSSARY) if (re.test(n)) extra += " " + en;
  const base = tokens(n).filter(t => !QSTOP.has(t) && !(lang === "sv" && SV_STOP.has(t)));
  return { lang, terms: [...new Set([...base, ...tokens(extra)])].slice(0, 28), strict: lang === "sv" ? new Set(tokens(extra)) : null };
}
