// After a build: every internal link the security check can produce must exist in dist/ (guides, recipes, tools).
const fs = require("node:fs"), path = require("node:path");
const SC = require("../assets/security-check.js");
const dist = path.join(__dirname, "..", "dist");
let bad = 0, n = 0;
for (const [k, l] of Object.entries(SC.LINKS)) {
  if (/^https?:/.test(l.u)) continue;
  n++;
  if (!fs.existsSync(path.join(dist, l.u))) { bad++; console.log("MISSING", k, l.u); }
}
// NEXT links are defined in the UI part; check the guide paths mentioned there too.
const src = fs.readFileSync(path.join(__dirname, "..", "assets", "security-check.js"), "utf8");
for (const m of src.matchAll(/u: "((?:guides|recipes|tools|code)\/[^"]+)"/g)) { n++; if (!fs.existsSync(path.join(dist, m[1]))) { bad++; console.log("MISSING", m[1]); } }
console.log(n + " internal link targets checked, " + bad + " missing");
process.exit(bad ? 1 : 0);
