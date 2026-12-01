"""Build the attack-view map page (map plan, steps 2-3).

  python tools/mapview/build.py <attack_id> [--px 1500]

Reads geo/<attack>.geojson (lines; its properties.view says what to show),
geo/candidates/<attack>.json (map measures) and the coded values, puts
everything in one local km frame, and writes out/<attack>-map.html from
template.html. The underlay is the sketch plate the lines were traced on,
placed by the same affine fit.

Coded values: from data/cases/<row>.json when the row is assembled. Rows the
assembler left incomplete (P20) are shown from the accepted codings with the
same precedence (gold row > sector coding > gold attack > attack coding), marked
"not assembled". Nothing here writes coded data.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from nmac import geo  # noqa: E402

HERE = Path(__file__).resolve().parent

# Flag thresholds (display only; Fable owns the rules).
DEPTH_GAP_KM = 0.5
WIDTH_GAP = 0.20
ORDERED_GAP = 0.30
LOW_COVER = 0.8
LOW_CONF = 0.5


def field(rec):
    if not rec:
        return None
    return dict(value=rec.get("value"), quote=rec.get("quote"), source=rec.get("source_id"),
                conf=rec.get("confidence"), coder=(rec.get("coder") or {}).get("name"))


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


class Codings:
    """Read-only view of accepted codings, for rows the assembler did not write."""

    def __init__(self):
        from nmac.assemble import _choose
        from nmac.jobs import JobStore
        from nmac.schema import CONFIDENCE_FLOOR
        st = JobStore(ROOT)
        self.pre = st.accepted_outputs("code_pre")
        self.sec = st.accepted_outputs("code_sector")
        self.out = st.accepted_outputs("code_outcome")
        self.choose, self.floor = _choose, CONFIDENCE_FLOOR

    def pick(self, codings, key, f):
        c = [x["output"][f] for x in codings.get(key, []) if isinstance(x["output"].get(f), dict)]
        return self.choose(c)[0] if c else None

    def row(self, cid, attack):
        gold = _load(ROOT / "data" / "gold" / f"{cid}.json") or {}
        gatt = _load(ROOT / "data" / "gold" / f"{attack}.json") or {}

        def pre(f):
            return (gold.get("pre", {}).get(f) or self.pick(self.sec, cid, f)
                    or gatt.get("pre", {}).get(f) or self.pick(self.pre, attack, f))

        def out(f):
            return gold.get("outcomes", {}).get(f) or self.pick(self.out, cid, f)

        return dict(pre={f: pre(f) for f in ("front_width_km", "objective_depth_km", "warning",
                                              "force_ratio", "method")},
                    outcomes={f: out(f) for f in ("depth_km", "broke", "exploited")})


def flags_for(m, c, floor):
    out = []
    dc, dm = (c["depth"] or {}).get("value"), m.get("depth_km")
    if dc is not None and dm is not None and abs(dc - dm) >= DEPTH_GAP_KM:
        out.append(dict(kind="depth", text=f"Depth: map {dm:.2f} km, coded {dc:.2f} km"))
    if m.get("depth_cover", 1) < LOW_COVER:
        out.append(dict(kind="cover", text=f"Later line meets {round(m['depth_cover'] * 100)}% "
                                          "of the earlier line; depth is partial"))
    wc, wm = (c["width"] or {}).get("value"), m.get("width_km")
    if wc and wm and abs(wm - wc) / wc > WIDTH_GAP:
        out.append(dict(kind="width", text=f"Width: map {wm:.2f} km, coded {wc:.2f} km"))
    oc, om = (c["ordered"] or {}).get("value"), m.get("ordered_km")
    if oc and om and abs(om - oc) / oc > ORDERED_GAP:
        out.append(dict(kind="ordered", text=f"Objective: map {om:.2f} km, coded {oc:.2f} km"))
    for k in ("width", "depth", "ordered"):
        f = c[k]
        if f and f["conf"] is not None and isinstance(f["value"], (int, float)) and f["conf"] < LOW_CONF:
            extra = " (under the P20 floor)" if floor and f["conf"] < floor else ""
            out.append(dict(kind="conf", text=f"Coded {k} confidence {f['conf']:.2f}{extra}"))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("attack")
    ap.add_argument("--px", type=int, default=1500, help="underlay width in pixels")
    a = ap.parse_args()

    gj = json.loads((ROOT / "geo" / f"{a.attack}.geojson").read_text(encoding="utf-8"))
    cand = json.loads((ROOT / "geo" / "candidates" / f"{a.attack}.json").read_text(encoding="utf-8"))
    meta = gj.get("properties", {})
    view = meta["view"]
    feats = gj["features"]
    all_ll = [p for f in feats for p in (f["geometry"]["coordinates"]
              if f["geometry"]["type"] == "LineString" else [f["geometry"]["coordinates"]])]
    fr = geo.frame_for(all_ll)

    def km(p):
        x, y = fr.xy(p)
        return [round(x, 4), round(-y, 4)]  # SVG y grows south

    # Underlay: crop, shrink, and the affine from image pixels to frame km.
    import plates
    u = view["underlay"]
    M, res = plates.fit([dict(name=n, px=p, lonlat=g) for n, p, g in u["control"]])
    x0, y0, x1, y1 = u["crop"]
    img = Image.open(ROOT / u["plate"]).convert("L").crop((x0, y0, x1, y1))
    s = a.px / (x1 - x0)
    img = img.resize((a.px, round((y1 - y0) * s)), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=72, optimize=True, progressive=True)
    href = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    # image px (u,v) -> plate px (x0+u/s, y0+v/s) -> lonlat via M -> km (x, -y)
    P = np.array([[1 / s, 0, x0], [0, 1 / s, y0], [0, 0, 1.0]])
    L = np.vstack([M, [0, 0, 1]]) @ P
    K = np.array([[fr.kx, 0, -fr.lon0 * fr.kx], [0, -fr.ky, fr.lat0 * fr.ky], [0, 0, 1]])
    A = K @ L
    matrix = [A[0, 0], A[1, 0], A[0, 1], A[1, 1], A[0, 2], A[1, 2]]

    sectors, order, front, places = {}, [], None, []
    for f in feats:
        p = f["properties"]
        k = p.get("kind")
        if k == "front":
            front = dict(xy=[km(q) for q in f["geometry"]["coordinates"]], source=p.get("source"))
        elif k == "place":
            places.append(dict(name=p["name"], xy=km(f["geometry"]["coordinates"])))
        elif k in ("sector_start", "sector_night", "objective"):
            if p["case_id"] not in sectors:
                order.append(p["case_id"])
            s_ = sectors.setdefault(p["case_id"], {})
            s_[k.split("_")[-1]] = dict(xy=[km(q) for q in f["geometry"]["coordinates"]],
                                        source=p.get("source"), method=p.get("method"),
                                        confidence=p.get("confidence"), note=p.get("note"),
                                        label=p.get("label"), short=p.get("short"))

    codings = None
    rows = []
    for cid in order:
        geom = sectors[cid]
        rmeta = _load(ROOT / "data" / "meta" / f"{cid}.json") or {}
        case = _load(ROOT / "data" / "cases" / f"{cid}.json")
        status = "assembled"
        if not case:
            codings = codings or Codings()
            case = dict(rmeta, **codings.row(cid, rmeta.get("attack_id", a.attack)))
            status = "incomplete"
        pre, out = case.get("pre") or {}, case.get("outcomes") or {}
        coded = dict(width=field(pre.get("front_width_km")), depth=field(out.get("depth_km")),
                     ordered=field(pre.get("objective_depth_km")), broke=field(out.get("broke")),
                     exploited=field(out.get("exploited")))
        m = {k: v for k, v in cand["rows"][cid].items() if not k.endswith("note")}
        missing = [k for k in ("width", "depth", "ordered") if not coded[k]]
        floor = codings.floor if codings else None
        if floor is None:
            from nmac.schema import CONFIDENCE_FLOOR as floor
        name = (rmeta.get("name") or case.get("name") or cid).split(", ", 1)[-1]
        short = (geom["start"].get("short") or name.replace(" Division", "")
                 .replace("1st Cavalry", "1st Cav"))
        rows.append(dict(id=cid, row=rmeta.get("sector") or cid.rsplit("-", 1)[-1], name=name, short=short,
                         status=status, missing=missing,
                         start=geom["start"], night=geom.get("night"), objective=geom.get("objective"),
                         map=m, night_note=cand["rows"][cid].get("night_note"),
                         bounds_note=cand["rows"][cid].get("bounds_note") or geom["start"].get("note"),
                         objective_note=cand["rows"][cid].get("objective_note"),
                         coded=coded, flags=flags_for(m, coded, floor)))

    model = _load(ROOT / "out" / "explorer" / "model.json") or {}
    bundle = dict(
        in_model=[c["id"] for c in model.get("cases", [])],
        view={k: v for k, v in view.items() if k != "underlay"},
        image=dict(href=href, w=img.width, h=img.height, matrix=[round(v, 7) for v in matrix],
                   source=u.get("source")),
        front=front, places=places, rows=rows,
        thresholds=dict(depth_gap_km=DEPTH_GAP_KM, width_gap=WIDTH_GAP, ordered_gap=ORDERED_GAP,
                        low_cover=LOW_COVER, low_conf=LOW_CONF),
    )
    html = (HERE / "template.html").read_text(encoding="utf-8")
    from citations import display
    name = view.get("page_title") or view["title"].split(",")[0] + " Attack Map"
    html = re.sub(r"<title>[^<]*</title>", lambda _m: f"<title>NMAC · {name}</title>", html, count=1)
    html = html.replace('<a href="sources.html">', f'<a href="sources.html#{a.attack}">', 1)
    html = html.replace("/*DATA*/null", display(json.dumps(bundle, separators=(",", ":"))))
    dest = ROOT / "out" / f"{a.attack}-map.html"
    dest.write_text(html, encoding="utf-8")
    print(dest.name, f"{len(html) / 1024:.0f} KB, {len(rows)} rows")
    for r in rows:
        print(" ", r["row"], r["status"], [f["text"] for f in r["flags"]])


if __name__ == "__main__":
    main()
