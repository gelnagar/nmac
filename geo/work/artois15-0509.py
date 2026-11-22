"""Aubers Ridge, 9 May 1915: front line, attack points and first objective from BOH 1915 vol. II Sketch 3.

Plate: pilot/scans/boh-1915-2/plates/pages/p071r.png (p071 turned upright), "First Army
objectives, 9th May 1915". A small-scale plate (about 9.5 m per pixel, lines ~100 m
thick). It draws:
  British and German front lines   two heavy solid lines
  lines of the attacks             heavy arrows
  first objective                  dash-dot line marked 1
There is no line for the end of the day: no ground was held (8th Division held a
few lodgements, coded 0.27 km, which the plate does not draw).

What the map gives: the British front line and the first objective, so ordered
depth. What it does not give: frontages. The arrows only mark where each attack
went in, so each row's start line is PLACED, not measured: the coded frontage laid
along the traced British line, centred on the arrow's tail. Map width is left empty.

Run: python geo/work/artois15-0509.py   (from the project root)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]

import plates  # noqa: E402
from nmac import geo  # noqa: E402

ATTACK = "artois15-0509"
PLATE = "pilot/scans/boh-1915-2/plates/pages/p071r.png"

CONTROL = [  # plate px (upright) -> OSM village centre
    ("Laventie", (1260, 545), (2.7719156, 50.6283001)),
    ("Aubers", (1575, 875), (2.8257168, 50.5954349)),
    ("Fromelles", (1785, 790), (2.8549219, 50.6066721)),
    ("Herlies", (1770, 1060), (2.8537456, 50.5773885)),
    ("Illies", (1620, 1225), (2.8315834, 50.5615788)),
    # Lorgies (1418, 1260) left out: 1.3 km off the fit, the plate draws it schematically
    ("Neuve-Chapelle", (1300, 975), (2.7799149, 50.5838830)),
    ("Fournes-en-Weppes", (2040, 1005), (2.8889707, 50.5847131)),
    ("La Bassee", (1440, 1524), (2.8046597, 50.5316305)),
    ("Festubert", (990, 1435), (2.7365113, 50.5426104)),
    ("Givenchy", (1104, 1515), (2.7575210, 50.5289471)),
]

FRONT = {  # British front line (the outer of the two heavy lines), waypoints
    "north": [(1500, 692), (1600, 662), (1700, 650), (1800, 617), (1900, 572)],
    "south": [(1105, 1280), (1100, 1240), (1102, 1195), (1150, 1160), (1210, 1137),
              (1260, 1110), (1300, 1075), (1330, 1035), (1350, 1000)],
}
ROWS = {  # front stretch, arrow tail, note
    "d08": ("north", (1700, 655), "8th", "Northern attack at Rouges Bancs (IV Corps)"),
    "dme": ("south", (1285, 1095), "Meerut", "Southern attack, Indian Corps, at Rue du Bois"),
    "d01": ("south", (1140, 1220), "1st", "Southern attack, I Corps, right of the Meerut Division"),
}
OBJECTIVE = [(1760, 660), (1805, 745), (1770, 875), (1730, 920), (1690, 970), (1640, 1010),
             (1637, 1065), (1625, 1100), (1600, 1155), (1580, 1190), (1550, 1220), (1505, 1250),
             (1470, 1275), (1410, 1310), (1315, 1355), (1270, 1365), (1220, 1380), (1190, 1410)]
OBJ_SLICE = {"d08": (0, 7), "dme": (5, 13), "d01": (11, 18)}  # the stretch each arrow points at
TOWARD = (2.84, 50.575)  # German side, toward Aubers ridge / Illies
MAX_KM = 5.0


def coded_width(cid):
    c = json.loads((ROOT / "data" / "cases" / f"{cid}.json").read_text(encoding="utf-8"))
    return c["pre"]["front_width_km"]["value"]


def placed(path_ll, tail_ll, width_km, f):
    """Stretch of the traced line, width_km long, centred on the point nearest tail."""
    xy = np.array([f.xy(p) for p in path_ll])
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
    q = np.array(f.xy(tail_ll))
    k = int(np.hypot(*(xy - q).T).argmin())
    a, b = s[k] - width_km / 2, s[k] + width_km / 2
    out = []
    for t in np.linspace(max(a, 0), min(b, s[-1]), 30):
        i = min(int(np.searchsorted(s, t, side="right")) - 1, len(s) - 2)
        u = (t - s[i]) / (s[i + 1] - s[i])
        out.append(list(np.array(path_ll[i]) * (1 - u) + np.array(path_ll[i + 1]) * u))
    return out


def main():
    M, res = plates.fit([dict(name=n, px=p, lonlat=g) for n, p, g in CONTROL])
    m = plates.load(str(ROOT / PLATE))
    hv = ndi.binary_opening(m, structure=np.ones((5, 5), bool))
    fronts = {k: plates.simplify(plates.trace(hv, wp, 7), 2.0) for k, wp in FRONT.items()}
    fronts_ll = {k: plates.to_lonlat(M, v) for k, v in fronts.items()}
    obj_ll = plates.to_lonlat(M, OBJECTIVE)
    f = geo.frame_for([p for v in fronts_ll.values() for p in v] + obj_ll)
    feats = [dict(type="Feature", geometry=dict(type="LineString", coordinates=fronts_ll[k]),
                  properties=dict(kind="front", side="british", time="1915-05-09T05:40",
                                  label="British front line", source="boh-ii sketch 3",
                                  method="traced", confidence=0.4)) for k in ("north", "south")]
    cands, start_px = {}, {}
    for row, (fk, tail, short, note) in ROWS.items():
        cid = f"{ATTACK}-{row}"
        w = coded_width(cid)
        start = placed(fronts_ll[fk], plates.to_lonlat(M, [tail])[0], w, f)
        a, b = OBJ_SLICE[row]
        mm = geo.sector_measures(start, list(TOWARD), objective=obj_ll[a:b], max_km=MAX_KM)
        obj = geo.clip_by_rays(start, obj_ll[a:b], list(TOWARD), max_km=MAX_KM)
        mm.update(width_km=None, trace_km=None,
                  width_note=f"Not measured: the plate marks the attack by an arrow only. The start "
                             f"line is the coded {w:.2f} km laid on the traced front line, centred on "
                             "the arrow's tail.")
        cands[cid] = dict(mm, bounds_note=note,
                          night_note="None drawn: the plate shows no line for the end of the day.",
                          objective_note="First objective (dash-dot line marked 1), the stretch the row's arrow "
                                         "points at.")
        feats.append(dict(type="Feature", geometry=dict(type="LineString", coordinates=start),
                          properties=dict(kind="sector_start", case_id=cid, short=short, note=note,
                                          time="1915-05-09T05:40", source="boh-ii sketch 3",
                                          method="placed (coded width on traced line)", confidence=0.3)))
        if obj:
            feats.append(dict(type="Feature", geometry=dict(type="LineString", coordinates=obj),
                              properties=dict(kind="objective", case_id=cid, label="First objective",
                                              note="First objective, Sketch 3", source="boh-ii sketch 3",
                                              method="dash-dot points", confidence=0.4)))
        M_inv = np.linalg.inv(np.vstack([M, [0, 0, 1]]))
        start_px[row] = [tuple((M_inv @ [p[0], p[1], 1])[:2]) for p in start]
    for name, px, g in CONTROL:
        feats.append(dict(type="Feature", geometry=dict(type="Point", coordinates=list(g)),
                          properties=dict(kind="place", name=name, source="OSM")))
    view = dict(
        title="Aubers Ridge, 9 May 1915", page_title="Aubers Ridge Attack Map", basis="attacker",
        rows_heading="Divisions, north to south",
        lede="Two British attacks, north and south of Neuve Chapelle, after a forty-minute bombardment. "
             "Neither held ground by nightfall. The map shows where each attack went in and the first "
             "objective it was given.",
        keyframes=[dict(label="05:40, start of the bombardment", short="05:40 · Zero",
                        source="Sketch 3 (front line, arrows)"),
                   dict(label="Nightfall, 9 May: back on the start line", short="Nightfall",
                        source="Sketch 3 (no later line drawn)")],
        underlay=dict(plate=PLATE, crop=[900, 450, 2150, 1600],
                      control=[[n, list(p), list(g)] for n, p, g in CONTROL],
                      source="BOH 1915 vol. II, Sketch 3 (archive.org scan)"),
        interpolated_note="No line for the end of the day is drawn, so the start line is shown at both "
                          "ends of the slider.",
        method=["The British front line and the first objective are traced from Sketch 3, a small-scale "
                "plate of First Army objectives.",
                "The plate marks each attack by an arrow only, so frontages are not measured. Each row's "
                "start line is the coded frontage laid on the traced front line, centred on the arrow. "
                "Ordered depth is measured from that placed line to the stretch of first objective its "
                "arrow points at."],
        accuracy=[f"Sketch 3 is schematic. It is pinned to {len(CONTROL)} villages (residuals "
                  f"{min(round(r) for r in res)}-{max(round(r) for r in res)} m). At about 9.5 m per "
                  "pixel, its heavy lines are some 100 m thick, so take distances to about ±150 m. Lorgies was left out of the fit: the plate puts it 1.3 km "
                  "from where it is.",
                  "The coded ordered depth for the 1st and Meerut Divisions is to the Haute Deule canal "
                  "(the final objective), not to the first objective drawn here."])
    meta = dict(attack_id=ATTACK, crs="EPSG:4326", view=view,
                georef=dict(plate="p071r", control_points=len(CONTROL), residual_m=[round(r) for r in res]))
    (ROOT / "geo" / f"{ATTACK}.geojson").write_text(
        json.dumps(dict(type="FeatureCollection", properties=meta, features=feats), indent=1), encoding="utf-8")
    (ROOT / "geo" / "candidates" / f"{ATTACK}.json").write_text(
        json.dumps(dict(meta=meta, rows=cands), indent=2), encoding="utf-8")
    lines = {"front N": fronts["north"], "front S": fronts["south"], "objective": OBJECTIVE}
    lines.update({f"start {k}": v for k, v in start_px.items()})
    plates.overlay(str(ROOT / PLATE), lines, str(ROOT / "geo" / "work" / f"{ATTACK}-check.png"),
                   points=[(p[0], p[1], r) for r, (_, p, _, _) in ROWS.items()], scale=0.45)
    print("residual_m", [round(r) for r in res], "m/px", round(plates.metres_per_px(M, 50.58), 1))
    for cid, c in cands.items():
        print(cid, {k: v for k, v in c.items() if not k.endswith("note")})


if __name__ == "__main__":
    main()
