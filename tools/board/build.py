"""Build the what-if board: out/board.html.

  python tools/board/build.py

Takes the traced formation lines and sketch underlays from the built attack pages (out/*-map.html), the coded
pre-attack values from data/cases, the fitted parameters from out/explorer/model.json, and the in-browser
simulator from tools/sim.js (shared with the explorer). A sector with no complete case gets default
orders and is labelled as such.
"""
from __future__ import annotations

import base64
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from nmac.assemble import load_cases  # noqa: E402
from nmac.casebase import CaseBase  # noqa: E402
from citations import cite  # noqa: E402

ORDER = ["nchap15-0310", "ypres15-0422", "ypres15-0424", "ypres15-0501", "ypres15-0508", "artois15-0509",
         "ypres15-0524", "loos15-0925"]


def bundle(path: Path) -> dict:
    s = path.read_text(encoding="utf-8")
    return json.JSONDecoder().raw_decode(s[s.index("const D = ") + 10:])[0]


def mean(points):
    return [sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points)]


def unit(v):
    n = math.hypot(*v)
    return [v[0] / n, v[1] / n] if n > 1e-9 else None


def movement(row):
    if not row.get("night"):
        return [0.0, 0.0]
    a, b = mean(row["start"]["xy"]), mean(row["night"]["xy"])
    return [b[0] - a[0], b[1] - a[1]]


def direction(row, rows):
    """Which way this attack pushes: toward the ordered objective, else the way the line moved, else the way
    the other sectors of the same attack moved."""
    if row.get("objective"):
        a, b = mean(row["start"]["xy"]), mean(row["objective"]["xy"])
        return unit([b[0] - a[0], b[1] - a[1]])
    own = movement(row)
    if math.hypot(*own) >= 0.15:
        return unit(own)
    total = [sum(movement(r)[i] for r in rows) for i in (0, 1)]
    u = unit(total) if math.hypot(*total) >= 0.15 else None
    if u is None:  # square to the sector's own line, on the side it moved however little
        s = row["start"]["xy"]
        u = unit([-(s[-1][1] - s[0][1]), s[-1][0] - s[0][0]])
        if u[0] * own[0] + u[1] * own[1] < 0:
            u = [-u[0], -u[1]]
    return u


def main():
    model = json.loads((ROOT / "out" / "explorer" / "model.json").read_text(encoding="utf-8"))
    cases = load_cases(ROOT)
    base = CaseBase.from_cases(cases)
    coded = {c.case_id: (base.rows[i], bool(base.obs.broke[i]), float(base.obs.depth_km[i]))
             for i, c in enumerate(cases)}
    images, fronts = {}, []
    for aid in ORDER:
        d = bundle(ROOT / "out" / f"{aid}-map.html")
        key = hashlib.sha1((d["image"]["href"] + json.dumps(d["image"]["matrix"])).encode()).hexdigest()[:10]
        if key not in images:  # each sketch ships once, as its own file beside the page, loaded when shown
            img = dict(d["image"])
            head, data = img["href"].split(",", 1)
            ext = "jpg" if "jpeg" in head else "png"
            (ROOT / "out" / "board").mkdir(exist_ok=True)
            (ROOT / "out" / "board" / f"{key}.{ext}").write_bytes(base64.b64decode(data))
            img["href"] = f"board/{key}.{ext}"
            images[key] = img
        meta = {r["id"]: json.loads((ROOT / "data" / "meta" / f"{r['id']}.json").read_text(encoding="utf-8"))
                for r in d["rows"]}
        dirs = [direction(r, d["rows"]) for r in d["rows"]]
        # one push per attack: a sector pointing far from the widest sector's direction takes that direction
        if d["view"].get("basis") == "defender":
            main_dir = dirs[max(range(len(dirs)), key=lambda i: math.dist(d["rows"][i]["start"]["xy"][0], d["rows"][i]["start"]["xy"][-1]))]
            dirs = [u if u[0] * main_dir[0] + u[1] * main_dir[1] > 0.5 else main_dir for u in dirs]
        sectors = []
        for r, push in zip(d["rows"], dirs):
            m = meta[r["id"]]
            role = m.get("row_basis") or d["view"].get("basis") or "attacker"
            if r["id"] in coded:
                f, broke, depth = coded[r["id"]]
                orders = dict(novel=0 if f["method"] == "none" else 1, tau=round(float(f["months_since_first_use"]), 1),
                              warning=int(round(f["warning"])), counter=int(round(f["countermeasures"])),
                              reserves=int(round(f["reserves_in_reach"])), fr=round(float(f["force_ratio"]), 2),
                              od=round(max(0.5, float(f["objective_depth_km"])), 1))
                record = json.loads((ROOT / "data" / "cases" / f"{r['id']}.json").read_text(encoding="utf-8"))
                where = record["outcomes"]["broke"].get("source_id") or ""
                history = (f"History (coded): the line {'broke' if broke else 'held'}; the attack advanced "
                           f"{depth:.2f} km. Method coded as {f['method']}."
                           + (f" ({cite(where)}.)" if cite(where) != where else ""))
                short = f"{'broke' if broke else 'held'}, {depth:.1f} km"
            else:
                orders = dict(novel=1, tau=0.0, warning=0, counter=0, reserves=1, fr=1.5, od=8.0)
                history = ("This sector has no complete case record, so its orders are the reference attack, "
                           "not history.")
                short = "not coded"
            sectors.append(dict(id=r["id"], name=r["name"], short=r["short"], role=role, coded=r["id"] in coded,
                                start=r["start"]["xy"], night=(r.get("night") or {}).get("xy"),
                                dir=[round(v, 4) for v in push], orders=orders,
                                history=history, short_history=short))
        fronts.append(dict(id=aid, title=d["view"]["title"], image=key, places=d["places"],
                           frontline=(d.get("front") or {}).get("xy"), sectors=sectors))
    sim = (ROOT / "tools" / "sim.js").read_text(encoding="utf-8")
    board = dict(fixed=model["fixed"], fronts=fronts, images=images)
    page = (Path(__file__).parent / "template.html").read_text(encoding="utf-8")
    page = page.replace("/*SIM*/", "const M = {fits: " + json.dumps({k: model["fits"][k] for k in ("fixed", "fitted")})
                        + "};\nconst S = {novel:1,tau:0,fr:1.5,warning:0,counter:0,reserves:1,od:8};\n" + sim)
    page = page.replace("/*BOARD*/null", json.dumps(board, separators=(",", ":")))
    (ROOT / "out" / "board.html").write_text(page, encoding="utf-8")
    n = sum(len(f["sectors"]) for f in fronts)
    print(f"out/board.html: {len(fronts)} fronts, {n} sectors, "
          f"{sum(s['coded'] for f in fronts for s in f['sectors'])} coded, {len(page) // 1024} KB")
    for f in fronts:
        print(" ", f["id"], [(s["short"], s["role"][:3], s["dir"], s["coded"]) for s in f["sectors"]])


if __name__ == "__main__":
    main()
