"""Build the combined map page: series view + attack view (map plan, step 4).

  python tools/mapview/series.py [--px 1400]

Series: the Ypres 1915 attacks on the Sketch B ground, in date order, from
geo/ypres15-series.geojson (the dated lines) and geo/ypres15-MMDD.geojson (rows).
Per attack: ground lost on the map (width-weighted mean of the row depths) next
to the coded depth (mean over rows that have one). A counter shows how many uses
the method has had and the months since its first use (gas only; the 8 May
control does not count).
Attack view: an attack picker over the per-attack pages (out/<attack>-map.html),
which build.py writes; they are loaded in a frame, so publish them with this page.

No effective-window figure here (map plan: not before PL5). Nothing here writes
coded data.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools"), str(HERE)]
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import build  # noqa: E402
from nmac import geo  # noqa: E402

SERIES = ["ypres15-0422", "ypres15-0424", "ypres15-0501", "ypres15-0508", "ypres15-0524"]
LINE_TIMES = ["1915-04-22", "1915-04-23", "1915-04-30", "1915-05-04", "1915-05-13", "final"]
# (before line, after line) per attack, indices into LINE_TIMES
SPAN = {"ypres15-0422": (0, 1), "ypres15-0424": (1, 2), "ypres15-0501": (2, 3),
        "ypres15-0508": (3, 4), "ypres15-0524": (4, 5)}
ATTACKS = ["nchap15-0310", "ypres15-0422", "ypres15-0424", "ypres15-0501", "ypres15-0508",
           "artois15-0509", "ypres15-0524", "loos15-0925"]
UNMAPPED_TITLE = {"loos15-1013": "Hohenzollern Redoubt, 13 October 1915",
                  "loos15-1013q": "Quarries, 13 October 1915", "hulluch16-0427": "Hulluch, 27 April 1916"}
UNMAPPED = {"loos15-1013": "Not drawn: on the 13 Oct plate the night positions, the battalion bars and "
                           "the trenches merge at this scan's resolution.",
            "loos15-1013q": "Not drawn: same plate as 13 Oct.",
            "hulluch16-0427": "No map has been drawn for this attack."}


def _load(p):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def meta_for(attack):
    for p in sorted((ROOT / "data" / "meta").glob(f"{attack}-*.json")):
        return _load(p)
    return {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--px", type=int, default=1400)
    a = ap.parse_args()

    sg = _load(ROOT / "geo" / "ypres15-series.geojson")
    gjs = {k: _load(ROOT / "geo" / f"{k}.geojson") for k in SERIES}
    cands = {k: _load(ROOT / "geo" / "candidates" / f"{k}.json") for k in SERIES}
    lines_ll = {f["properties"]["time"]: f["geometry"]["coordinates"] for f in sg["features"]
                if f["properties"].get("kind") == "front"}
    labels = {f["properties"]["time"]: f["properties"]["label"] for f in sg["features"]
              if f["properties"].get("kind") == "front"}
    places_ll = [(f["properties"]["name"], f["geometry"]["coordinates"]) for f in sg["features"]
                 if f["properties"].get("kind") == "place"]
    fr = geo.frame_for([p for v in lines_ll.values() for p in v])

    def km(p):
        x, y = fr.xy(p)
        return [round(x, 4), round(-y, 4)]

    # Underlay: Sketch B, placed as on the 22 Apr page.
    import plates
    u = gjs["ypres15-0422"]["properties"]["view"]["underlay"]
    M, _ = plates.fit([dict(name=n, px=p, lonlat=g) for n, p, g in u["control"]])
    x0, y0, x1, y1 = u["crop"]
    img = Image.open(ROOT / u["plate"]).convert("L").crop((x0, y0, x1, y1))
    s = a.px / (x1 - x0)
    img = img.resize((a.px, round((y1 - y0) * s)), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=70, optimize=True, progressive=True)
    P = np.array([[1 / s, 0, x0], [0, 1 / s, y0], [0, 0, 1.0]])
    K = np.array([[fr.kx, 0, -fr.lon0 * fr.kx], [0, -fr.ky, fr.lat0 * fr.ky], [0, 0, 1]])
    A = K @ np.vstack([M, [0, 0, 1]]) @ P

    codings = None
    first = None
    uses = 0
    steps = []
    for k in SERIES:
        meta = meta_for(k)
        gas = meta.get("kind") == "novel"
        d = date.fromisoformat(meta["date"])
        if gas:
            uses += 1
            first = first or d
        rows, rows_map = [], []
        feats = gjs[k]["features"]
        by = {}
        for f in feats:
            p = f["properties"]
            if p.get("kind") in ("sector_start", "sector_night"):
                by.setdefault(p["case_id"], {})[p["kind"].split("_")[1]] = f["geometry"]["coordinates"]
                if p["kind"] == "sector_start":
                    by[p["case_id"]]["short"] = p.get("short")
        for cid, g in by.items():
            rm = _load(ROOT / "data" / "meta" / f"{cid}.json") or {}
            case = _load(ROOT / "data" / "cases" / f"{cid}.json")
            if not case:
                codings = codings or build.Codings()
                case = codings.row(cid, k)
            dc = ((case.get("outcomes") or {}).get("depth_km") or {}).get("value")
            m = cands[k]["rows"][cid]
            rows.append(dict(id=cid, name=(rm.get("name") or cid).split(", ", 1)[-1],
                             short=g.get("short") or cid.rsplit("-", 1)[-1],
                             start=[km(q) for q in g["start"]],
                             night=[km(q) for q in g["night"]] if g.get("night") else None,
                             map=m.get("depth_km"), width=m.get("width_km"), coded=dc))
        w = [(r["map"], r["width"]) for r in rows if r["map"] is not None and r["width"]]
        map_mean = sum(dm * wd for dm, wd in w) / sum(wd for _, wd in w) if w else None
        cd = [r["coded"] for r in rows if r["coded"] is not None]
        b, e = SPAN[k]
        steps.append(dict(
            id=k, date=meta["date"], title=gjs[k]["properties"]["view"]["title"],
            gas=gas, use=uses if gas else None, months=round((d - first).days / 30.44, 1) if first else None,
            before=b, after=e, rows=rows, map_mean=None if map_mean is None else round(map_mean, 2),
            coded_mean=round(sum(cd) / len(cd), 2) if cd else None, n_coded=len(cd), n_rows=len(rows),
            page=f"{k}-map.html"))

    attacks = []
    for k in ATTACKS:
        gj = _load(ROOT / "geo" / f"{k}.geojson")
        meta = meta_for(k)
        attacks.append(dict(id=k, title=gj["properties"]["view"]["title"], page=f"{k}-map.html",
                            kind=meta.get("kind"), basis=meta.get("row_basis")))
    for k, why in UNMAPPED.items():
        meta = meta_for(k)
        attacks.append(dict(id=k, title=UNMAPPED_TITLE[k],
                            page=None, note=why, kind=meta.get("kind")))

    bundle = dict(
        image=dict(href="data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode(),
                   w=img.width, h=img.height,
                   matrix=[round(v, 7) for v in [A[0, 0], A[1, 0], A[0, 1], A[1, 1], A[0, 2], A[1, 2]]]),
        lines=[dict(time=t, label=labels[t], xy=[km(q) for q in lines_ll[t]]) for t in LINE_TIMES],
        places=[dict(name=n, xy=km(g)) for n, g in places_ll],
        steps=steps, attacks=attacks)
    html = (HERE / "series.html").read_text(encoding="utf-8")
    from citations import display
    html = html.replace("/*DATA*/null", display(json.dumps(bundle, separators=(",", ":"))))
    dest = ROOT / "out" / "nmac-map.html"
    dest.write_text(html, encoding="utf-8")
    print(dest.name, f"{len(html) / 1024:.0f} KB")
    for st in steps:
        print(" ", st["id"], "gas" if st["gas"] else "control", st["use"], st["months"],
              "map", st["map_mean"], "coded", st["coded_mean"], f"({st['n_coded']}/{st['n_rows']})")


if __name__ == "__main__":
    main()
