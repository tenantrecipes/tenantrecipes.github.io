#!/usr/bin/env python3
"""Write Tenant Recipes news items after pre-build validation.

Usage: python3 tools/news.py --date YYYY-MM-DD --items items.py

items.py is a plain Python file that defines `items` (list of dicts: id,title,category,summary,why,todo,
effective_note,primary=(title,url),sources=[...], optional effective/related/ignite/ignite_area).
It may use D, src(t,u) and MC(n) which this script provides.

Writes data/news/<id>.json in the site repo (override with --out). Nothing is written if required
fields, dates, unique ids or hard link errors fail. Flaky link checks (timeouts, 403s) warn only.
"""
import argparse, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_news as CN

ap = argparse.ArgumentParser()
ap.add_argument("--date", required=True)
ap.add_argument("--items", required=True)
ap.add_argument("--out", default=str(ROOT / "data" / "news"))
ap.add_argument("--no-links", action="store_true", help="skip link checks (schema, dates and ids still run)")
ap.add_argument("--root", default=str(ROOT), help="site repo root used for unique-id and internal-link checks")
a = ap.parse_args()
D = a.date
out = pathlib.Path(a.out)
out.mkdir(parents=True, exist_ok=True)


def src(t, u, c=D):
    return {"title": t, "url": u, "checked": c}


MC = lambda n: f"https://mc.merill.net/message/{n}"
ns = {"D": D, "src": src, "MC": MC, "json": json}
exec(open(a.items).read(), ns)

built = []
for it in ns["items"]:
    d = {"id": it["id"], "status": "published", "title": it["title"], "date": D, "category": it["category"]}
    if it.get("ignite"):
        d["ignite"] = True
        if it.get("ignite_area"):
            d["ignite_area"] = it["ignite_area"]
    d.update(summary=it["summary"], why=it["why"], todo=it["todo"])
    if it.get("effective"):
        d["effective"] = it["effective"]
    if it.get("effective_note") is not None:
        d["effective_note"] = it["effective_note"]
    d["primary"] = {"title": it["primary"][0], "url": it["primary"][1]}
    if it.get("related"):
        d["related"] = [{"title": x, "url": y} for x, y in it["related"]]
    if it.get("recipe"):
        d["recipe"] = it["recipe"]
    d["sources"] = it["sources"]
    d["last_verified"] = D
    built.append(d)

report = CN.validate_new([("news", d) for d in built], pathlib.Path(a.root),
                         check_links=not a.no_links)
rc = CN.print_report(report)
if rc != 0:
    sys.exit(rc)

for d in built:
    dest = out / f'{d["id"]}.json'
    dest.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
    print(d["id"], len(d["title"]))
