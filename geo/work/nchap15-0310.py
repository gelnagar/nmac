"""Neuve Chapelle, 10 Mar 1915: start line and nightfall line from BOH 1915 vol. I Sketch 4.

Plate: pilot/scans/boh-1915-1/plates/s04.png, "Battle of Neuve Chapelle, 10th March
1915. Situation at nightfall." One plate carries both lines:
  old British front line   dashed (the start line)
  line at nightfall        large round dots, unit names beside them
Georef: four points (village, hamlet, memorial at the Port Arthur crossroads, wood
centroid). Few points, so the residuals are a weak check; distances are
taken on the one plate. The scan squeezed the plate unevenly, as with Sketch B.

Start line: snapped between waypoints on the dashed old British front line.
Nightfall: centres of dots found automatically (tools/symbols.py), listed north
to south per row; isolated dots of parties in rear are left out.
Rows: the 8th Division (23rd and 25th Brigades) north, the Meerut Division
(Garhwal Brigade) south; boundary read from the unit names on the sketch.

Run: python geo/work/nchap15-0310.py   (from the project root)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]

import plates  # noqa: E402
from nmac import geo  # noqa: E402

ATTACK = "nchap15-0310"
PLATE = "pilot/scans/boh-1915-1/plates/s04.png"

CONTROL = [
    ("Neuve-Chapelle", (1045, 1465), (2.7799149, 50.5838830)),
    ("Pietre", (1715, 1150), (2.8052289, 50.5918509)),
    ("Port Arthur (Indian Memorial)", (893, 1975), (2.7747864, 50.5751551)),
    ("Bois du Biez", (1530, 1950), (2.7926630, 50.5783668)),
]

# on the dashed line itself (its label letters sit on it), not the road just west of it
START_WP = [(1022, 700), (1000, 800), (978, 889), (945, 990), (911, 1089), (865, 1170), (822, 1244),
            (790, 1330), (760, 1430), (733, 1533), (722, 1620), (722, 1689), (756, 1778), (810, 1850),
            (867, 1911), (900, 1956), (915, 2030), (933, 2111)]
BOUNDS = [("d08", (1022, 700), "8th", "23rd and 25th Brigades, from opposite Moated Grange"),
          ("dme", (722, 1689), "Meerut", "Garhwal Brigade, south of the 8th Division to Port Arthur"),
          ("end", (933, 2111), None, "")]

NIGHT = {  # dot centres, north to south
    "d08": [(1237, 750), (1294, 842), (1355, 932), (1350, 1032), (1305, 1121), (1302, 1194),
            (1277, 1258), (1229, 1339), (1189, 1395), (1156, 1460), (1153, 1540), (1140, 1590)],
    "dme": [(1140, 1590), (1132, 1613), (1100, 1685), (1084, 1766), (1052, 1839), (1035, 1887),
            (979, 1968), (947, 2073), (935, 2145)],
}
NIGHT_NOTES = {
    "d08": "From 2/Wiltshire near Mauquissart, down the east edge of Neuve Chapelle to the "
           "Smith-Dorrien trench (25th Brigade).",
    "dme": "Garhwal Brigade (2/3 and 2/8 Gurkhas, 2/39 Garhwal Rifles) on the Smith-Dorrien "
           "line south of the village.",
}
TOWARD = (2.80, 50.58)  # German side (Bois du Biez / Pietre)


def main():
    M, res = plates.fit([dict(name=n, px=p, lonlat=g) for n, p, g in CONTROL])
    m = plates.load(str(ROOT / PLATE))
    path = plates.simplify(plates.trace(m, START_WP, 7), 2.0)
    import numpy as np
    arr = np.array(path)
    idx = [int(np.hypot(*(arr - np.array(p)).T).argmin()) for _, p, _, _ in BOUNDS]
    toward = list(TOWARD)
    feats = [dict(type="Feature", geometry=dict(type="LineString",
                                                coordinates=plates.to_lonlat(M, path[idx[0]: idx[-1] + 1])),
                  properties=dict(kind="front", side="british", time="1915-03-10T07:30",
                                  label="Old British front line", source="boh-i sketch 4",
                                  method="traced", confidence=0.6))]
    cands = {}
    for i in range(len(BOUNDS) - 1):
        row, _, short, note = BOUNDS[i]
        cid = f"{ATTACK}-{row}"
        start = plates.to_lonlat(M, path[idx[i]: idx[i + 1] + 1])
        night = plates.to_lonlat(M, NIGHT[row])
        mm = geo.sector_measures(start, toward, after=night)
        cands[cid] = dict(mm, night_note=NIGHT_NOTES[row], bounds_note=note)
        feats.append(dict(type="Feature", geometry=dict(type="LineString", coordinates=start),
                          properties=dict(kind="sector_start", case_id=cid, short=short, note=note,
                                          time="1915-03-10T07:30", source="boh-i sketch 4",
                                          method="traced", confidence=0.6)))
        feats.append(dict(type="Feature", geometry=dict(type="LineString", coordinates=night),
                          properties=dict(kind="sector_night", case_id=cid, time="1915-03-10T18:00",
                                          source="boh-i sketch 4", method="dots", confidence=0.6,
                                          note=NIGHT_NOTES[row])))
    for name, px, g in CONTROL:
        feats.append(dict(type="Feature", geometry=dict(type="Point", coordinates=list(g)),
                          properties=dict(kind="place", name=name.split(" (")[0], source="OSM")))
    view = dict(
        title="Neuve Chapelle, 10 March 1915", page_title="Neuve Chapelle Attack Map", basis="attacker",
        rows_heading="Divisions, north to south",
        lede="The British control case: no gas, a short hurricane bombardment, and a break-in that took "
             "the village by mid-morning. The map shows the old British front line and the line held at "
             "nightfall.",
        keyframes=[dict(label="07:30, start of the bombardment", short="07:30 · Zero",
                        source="Sketch 4 (old front line)"),
                   dict(label="Nightfall, 10 March", short="Nightfall", source="Sketch 4")],
        underlay=dict(plate=PLATE, crop=[450, 450, 1950, 2450],
                      control=[[n, list(p), list(g)] for n, p, g in CONTROL],
                      source="BOH 1915 vol. I, Sketch 4 (archive.org scan)"),
        interpolated_note="Only the old front line and the nightfall line are known. Anything between "
                          "them is a straight blend, drawn so the change is easy to see.",
        method=["Both lines come from Sketch 4, which draws the old British front line (dashed) and the "
                "line held at nightfall (large dots) on one plate. The dots were found automatically and "
                "checked by eye; the start line was snapped between waypoints on the dashed line.",
                "The division boundary is read from the unit names beside the dots."],
        accuracy=[f"Sketch 4 is pinned to only {len(CONTROL)} points (residuals "
                  f"{min(round(r) for r in res)}-{max(round(r) for r in res)} m), so the absolute position "
                  "is a weak fit. Distances are measured on the one plate.",
                  "The plate's scale bar gives about 2.3 m per pixel; line placement adds 20-50 m."])
    meta = dict(attack_id=ATTACK, crs="EPSG:4326", view=view,
                georef=dict(plate="s04", control_points=len(CONTROL), residual_m=[round(r) for r in res]))
    (ROOT / "geo" / f"{ATTACK}.geojson").write_text(
        json.dumps(dict(type="FeatureCollection", properties=meta, features=feats), indent=1), encoding="utf-8")
    (ROOT / "geo" / "candidates" / f"{ATTACK}.json").write_text(
        json.dumps(dict(meta=meta, rows=cands), indent=2), encoding="utf-8")
    plates.overlay(str(ROOT / PLATE), {"start": path[idx[0]: idx[-1] + 1],
                                       "night d08": NIGHT["d08"], "night dme": NIGHT["dme"]},
                   str(ROOT / "geo" / "work" / f"{ATTACK}-check.png"),
                   points=[(p[0], p[1], b) for b, p, _, _ in BOUNDS], scale=0.45)
    print("residual_m", [round(r) for r in res])
    for cid, c in cands.items():
        print(cid, {k: v for k, v in c.items() if not k.endswith("note")})


if __name__ == "__main__":
    main()
