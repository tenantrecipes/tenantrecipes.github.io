#!/usr/bin/env python3
"""Write Tenant Recipes cyber items after pre-build validation.

Usage: python3 tools/cyber.py --date YYYY-MM-DD --items items.py

items.py defines `E` (list of dicts). May use D, s(t,u) and KEV.

Writes data/cyber/<id>.json in the site repo (override with --out). Nothing is written if required
fields, dates, unique ids or hard link errors fail. Flaky link checks (timeouts, 403s) warn only.
"""
import argparse, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_news as CN

ap = argparse.ArgumentParser()
ap.add_argument("--date", required=True)
ap.add_argument("--items", required=True)
ap.add_argument("--out", default=str(ROOT / "data" / "cyber"))
ap.add_argument("--no-links", action="store_true", help="skip link checks (schema, dates and ids still run)")
ap.add_argument("--root", default=str(ROOT), help="site repo root used for unique-id and internal-link checks")
a = ap.parse_args()
D = a.date
out = pathlib.Path(a.out)
out.mkdir(parents=True, exist_ok=True)


def s(t, u):
    return {"title": t, "url": u, "checked": D}


KEV = ("CISA Known Exploited Vulnerabilities Catalog",
       "https://www.cisa.gov/known-exploited-vulnerabilities-catalog")
base = dict(status="published", type="vulnerability", last_verified=D, verified_by="Pascal",
            created=D, updated=D)
ns = {"D": D, "s": s, "KEV": KEV, "json": json, "base": base}
exec(open(a.items).read(), ns)

built = []
for e in ns["E"]:
    d = {"id": e["id"], **base, **{k: v for k, v in e.items() if k != "id"}}
    built.append(d)

report = CN.validate_new([("cyber", d) for d in built], pathlib.Path(a.root),
                         check_links=not a.no_links)
rc = CN.print_report(report)
if rc != 0:
    sys.exit(rc)

for d in built:
    dest = out / f'{d["id"]}.json'
    dest.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
    action = d.get("action") or ""
    print(d["id"], len(d["title"]), len(action))
