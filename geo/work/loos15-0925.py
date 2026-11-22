"""Loos, 25 Sep 1915: front lines from BOH 1915 vol II sketches, and measures.

Plates (pilot/scans/boh-1915-2/plates, 400 dpi from the archive.org scan):
  s19  Sketch 19, "Dispositions at zero, 6.30 a.m."  -> start line, boundaries
  s29  Sketch 29, "The British line at night 25th/26th September" -> night positions

Method (map plan, step 1):
  1. s19 pixel -> lon/lat: affine fit to 7 villages (OSM coordinates).
  2. s29 pixel -> s19 pixel: affine from 29 matched base-map patches
     (tools/register.py); both sketches share one Ordnance Survey base.
  3. Start line: British front line on s19, traced by snapping between
     waypoints set by eye (tools/plates.py). Division boundaries are where the
     dashed divisional boundaries (and the Vermelles-Hulluch road) meet it.
  4. Night positions: the beaded "British line at night" on s29, read per
     division from automatically detected beads; one polyline per division,
     north to south across its own frontage (no folds). Isolated forward
     parties (26th Brigade in Pekin Trench, east of Hill 70) are left out.
  5. Measures (src/nmac/geo.py): width; depth = mean forward distance from the
     start line to the division's night line; ordered = to the objective line.

Every choice that is a judgement is in the data below, with a note.
Run: python geo/work/loos15-0925.py   (from the project root)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
import numpy as np  # noqa: E402

import plates  # noqa: E402
import register  # noqa: E402
from nmac import geo  # noqa: E402

PL = ROOT / "pilot/scans/boh-1915-2/plates"
ATTACK = "loos15-0925"

CONTROL_S19 = [  # pixel on s19 (village outline centre) -> OSM village point
    ("Auchy-les-Mines", (871, 943), (2.78550, 50.51145)),
    ("Haisnes", (1160, 1040), (2.80094, 50.50818)),
    ("Douvrin", (1521, 1021), (2.83181, 50.51019)),
    ("Vermelles", (367, 1458), (2.74653, 50.48846)),
    ("Hulluch", (1375, 1565), (2.81342, 50.48685)),
    ("Benifontaine", (1543, 1521), (2.83049, 50.48548)),
    ("Loos-en-Gohelle", (1015, 2085), (2.79259, 50.45761)),
]

START_WAYPOINTS = [(530, 505), (590, 600), (607, 700), (612, 800), (605, 900), (598, 1000),
                   (650, 1100), (700, 1180), (750, 1280), (775, 1340), (820, 1390), (850, 1440),
                   (870, 1500), (895, 1560), (895, 1610), (870, 1670), (820, 1720), (750, 1760),
                   (730, 1800), (730, 1900), (722, 2000), (690, 2060), (675, 2150), (662, 2200),
                   (645, 2320)]

# North to south: (row, s19 point where its frontage starts). The last entry
# is the south end of the assaulted front (level with the Double Crassier).
BOUNDS = [
    ("d02", (530, 505), "Corps boundary with the Indian Corps at Givenchy"),
    ("d09", (650, 1100), "dashed divisional boundary below '19th'"),
    ("d07", (770, 1330), "dashed divisional boundary below '26th'"),
    ("d01", (895, 1541), "Vermelles-Hulluch road (I/IV Corps boundary)"),
    ("d15", (750, 1760), "dashed divisional boundary south of '2nd'"),
    ("d47", (675, 2145), "dashed divisional boundary at Lens Road Redoubt"),
    ("end", (645, 2320), "47th Division right, at the Double Crassier"),
]
DIV_29 = 9  # 28th Bde (north) gained nothing; 26th Bde (south) held Fosse 8 and the Dump
D09_SPLIT = (700, 1180)  # s19 point between the 28th and 26th Brigades

# Night positions, s29 pixels (bead centres), north to south per division.
NIGHT_S29 = {
    "d09": [(1085, 1190), (1087, 1235), (1142, 1272), (1157, 1284), (1170, 1330)],
    "d07": [(1223, 1333), (1234, 1363), (1268, 1400), (1280, 1411), (1229, 1464), (1239, 1522),
            (1250, 1560)],
    "d01": [(1460, 1560), (1460, 1625), (1466, 1686), (1002, 1722), (983, 1756), (972, 1772),
            (961, 1790)],
    "d15": [(1330, 1760), (1330, 1875), (1382, 1930), (1409, 1954), (1422, 2018), (1406, 2119),
            (1347, 2196)],
    "d47": [(1002, 2140), (1002, 2210), (1022, 2219), (1034, 2300), (1009, 2376), (955, 2424)],
}
NIGHT_NOTES = {
    "d02": "No gain: night line is the start line (sketch shows no beads forward of it).",
    "d09": "28th Brigade half on the start line; 26th Brigade at Fosse 8 and the Dump. "
           "Beads in Pekin Trench near Haisnes (parties) left out.",
    "d07": "Quarries and the trench west of Cite St Elie.",
    "d01": "1st Brigade near the Lens road north of Puits 13bis; 2nd Brigade held up at Lone Tree.",
    "d15": "Chalk Pit Wood, Hill 70 west slope and redoubt. Beads east of Hill 70 "
           "(strongpoints III-V) left out as forward parties.",
    "d47": "Old German front line, the Loos road, and the Double Crassier flank.",
}

OBJECTIVES = {
    # Ordered objective lines. s19 pixels, or lon/lat where off the plate.
    "d02": {"s19": [(643, 371), (829, 571), (1136, 757), (1230, 1040)], "label": "2nd Div. objective",
            "note": "5th Bde: Canteleux and Chapelle St Roch; 6th and 19th Bdes: the railway "
                    "between Haisnes and the canal (boh-ii-p251-253)."},
    "d07": {"lonlat": [(2.89357, 50.51911), (2.89009, 50.49539), (2.88627, 50.47380)],
            "label": "Haute Deûle canal (9th, 7th)", "note": "Haute Deule canal, Bauvin - Meurchin - Pont-a-Vendin (I Corps orders)."},
    "d09": {"lonlat": [(2.89357, 50.51911), (2.89009, 50.49539), (2.88627, 50.47380)],
            "label": "Haute Deûle canal (9th, 7th)", "note": "As 7th: through Douvrin to the Haute Deule canal (boh-ii p. 19040 in OCR text)."},
}
TOWARD = (2.86, 50.48)  # a point on the German side


def main():
    M19, res19 = plates.fit([dict(name=n, px=p, lonlat=g) for n, p, g in CONTROL_S19])
    m_px = plates.metres_per_px(M19, 50.48)
    m19 = plates.load(str(PL / "s19_400.png"))
    m29 = plates.load(str(PL / "s29_400.png"))
    cs = [(x, y) for x in range(500, 1800, 300) for y in range(700, 2500, 300)]
    M29, rows, res29, keep = register.register(m19, m29, cs, guess=(64, 0))

    def s29_to_s19(pts):
        return [tuple(M29 @ np.array([x, y, 1.0])) for x, y in pts]

    def ll(pts):
        return plates.to_lonlat(M19, pts)

    path = plates.trace(m19, START_WAYPOINTS, 7)
    simp = plates.simplify(path, 2.0)
    arr = np.array(simp)

    def cut_index(p):
        return int(np.hypot(*(arr - np.array(p)).T).argmin())

    idx = [cut_index(p) for _, p, _ in BOUNDS]
    segs = {BOUNDS[i][0]: simp[idx[i]: idx[i + 1] + 1] for i in range(len(BOUNDS) - 1)}

    night = {"d02": segs["d02"]}
    split = cut_index(D09_SPLIT)
    north09 = simp[idx[1]: split + 1]
    night["d09"] = north09 + s29_to_s19(NIGHT_S29["d09"])
    for k in ("d07", "d01", "d15", "d47"):
        night[k] = s29_to_s19(NIGHT_S29[k])

    feats, cands = [], {}
    full = ll(simp[idx[0]: idx[-1] + 1])
    feats.append(dict(type="Feature", geometry=dict(type="LineString", coordinates=full),
                      properties=dict(kind="front", side="british", time="1915-09-25T06:30",
                                      label="British front line at zero", source="boh-ii sketch 19",
                                      method="traced", confidence=0.8)))
    for row, seg in segs.items():
        cid = f"{ATTACK}-{row}"
        start_ll = ll(seg)
        night_ll = ll(night[row])
        obj = OBJECTIVES.get(row)
        obj_ll = None
        if obj:
            obj_ll = [list(p) for p in obj["lonlat"]] if "lonlat" in obj else ll(obj["s19"])
        m = geo.sector_measures(start_ll, TOWARD, after=night_ll, objective=obj_ll)
        cands[cid] = dict(m, night_note=NIGHT_NOTES[row],
                          objective_note=obj["note"] if obj else None)
        feats.append(dict(type="Feature", geometry=dict(type="LineString", coordinates=start_ll),
                          properties=dict(kind="sector_start", case_id=cid, time="1915-09-25T06:30",
                                          source="boh-ii sketch 19", method="traced", confidence=0.8)))
        feats.append(dict(type="Feature", geometry=dict(type="LineString", coordinates=night_ll),
                          properties=dict(kind="sector_night", case_id=cid, time="1915-09-25T19:00",
                                          source="boh-ii sketch 29", method="beads",
                                          confidence=0.6, note=NIGHT_NOTES[row])))
        if obj_ll:
            feats.append(dict(type="Feature", geometry=dict(type="LineString", coordinates=obj_ll),
                              properties=dict(kind="objective", case_id=cid, note=obj["note"],
                                              label=obj.get("label"), method="placed", confidence=0.6)))
    for name, px, g in CONTROL_S19:
        feats.append(dict(type="Feature", geometry=dict(type="Point", coordinates=list(g)),
                          properties=dict(kind="place", name=name, source="OSM")))

    meta = dict(
        attack_id=ATTACK, crs="EPSG:4326",
        georef=dict(plate="s19", control_points=len(CONTROL_S19),
                    residual_m=[round(r) for r in res19], metres_per_px=round(m_px, 2),
                    note="Residuals mostly reflect OSM village points (town halls) vs the centre "
                         "of the village outline; relative distances on one plate are better than "
                         "absolute positions."),
        s29_to_s19=dict(matches=len(rows), kept=len(keep),
                        median_residual_px=round(float(np.median([res29[i] for i in keep])), 1)),
        bounds={b[0]: b[2] for b in BOUNDS},
    )
    s29 = meta["s29_to_s19"]
    meta["view"] = dict(
        title="Loos, 25 September 1915", page_title="Loos Attack Map", basis="attacker",
        rows_heading="Divisions, north to south",
        lede="The first British cloud-gas attack. Six divisions went over at 06:30. The map shows the "
             "start line at zero hour and the line each division held that night. Drag the slider to "
             "watch the ground taken.",
        keyframes=[dict(label="06:30, zero hour", short="06:30 · Zero hour", source="Sketch 19"),
                   dict(label="Night of 25/26 September", short="Night 25/26 Sep", source="Sketch 29")],
        underlay=dict(plate="pilot/scans/boh-1915-2/plates/s19_400.png", crop=[200, 250, 2147, 2600],
                      control=[[n, list(p), list(g)] for n, p, g in CONTROL_S19],
                      source="BOH 1915 vol. II, Sketch 19 (archive.org scan)"),
        interpolated_note="Only two moments are known: zero hour and night. Anything between them is a "
                          "straight blend of the two, drawn so the change is easy to see. It is not a "
                          "record of where anyone was at noon.",
        method=["The start line was traced on Sketch 19 (dispositions at zero hour). The night line comes "
                "from the beaded \"British line at night\" on Sketch 29, read division by division. Both "
                "sketches are in the British official history, 1915 vol. II."],
        accuracy=[f"Sketch 19 is pinned to {len(CONTROL_S19)} villages. The pins miss by "
                  f"{min(round(r) for r in res19)}-{max(round(r) for r in res19)} m, mostly because a "
                  "village's map point is its town hall, not the middle of its outline. That error moves "
                  "the whole map; it does not change distances.",
                  f"Sketch 29 is matched to Sketch 19 at {s29['kept']} of {s29['matches']} points, median "
                  f"miss {s29['median_residual_px']} px (about {round(s29['median_residual_px'] * m_px)} m). "
                  "Depths are measured between the two, so they carry this smaller error.",
                  f"One pixel on the plate is about {round(m_px, 1)} m. Line placement by eye adds roughly "
                  "50-100 m."])
    SHORT = {"d02": "2nd", "d09": "9th", "d07": "7th", "d01": "1st", "d15": "15th", "d47": "47th"}
    for ft in feats:
        if ft["properties"].get("kind") == "sector_start":
            ft["properties"]["short"] = SHORT[ft["properties"]["case_id"].rsplit("-", 1)[-1]]
    out = ROOT / "geo" / f"{ATTACK}.geojson"
    out.write_text(json.dumps(dict(type="FeatureCollection", properties=meta, features=feats),
                              indent=1), encoding="utf-8")
    cdir = ROOT / "geo" / "candidates"
    cdir.mkdir(exist_ok=True)
    (cdir / f"{ATTACK}.json").write_text(json.dumps(dict(meta=meta, rows=cands), indent=2),
                                         encoding="utf-8")

    # Check image: start (red), night (blue), objectives (green), on s19.
    lines = {}
    for row in segs:
        lines[f"start {row}"] = segs[row]
        lines[f"night {row}"] = night[row]
    plates.overlay(str(PL / "s19_400.png"),
                   {k: v for k, v in lines.items()},
                   str(ROOT / "geo" / "work" / f"{ATTACK}-check.png"),
                   points=[(p[0], p[1], b) for b, p, _ in BOUNDS], scale=0.45)
    print(json.dumps(meta, indent=1))
    for cid, c in cands.items():
        print(cid, {k: v for k, v in c.items() if not k.endswith("note")})


if __name__ == "__main__":
    main()
