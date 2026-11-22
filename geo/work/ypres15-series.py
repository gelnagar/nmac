"""Ypres 1915 series: the Allied line on six dates, from BOH 1915 vol. I Sketch B.

Plate: pilot/scans/boh-1915-1/plates/eB.png (400 dpi), "Ypres, 1915. The Stages of
the Battle". Its legend separates the lines only by pattern:
  22 Apr  heavy dashes          23 Apr  dash-dot
  30 Apr  large dots            4 May   dash and cross
  13 May  dash and small dots   final   solid
Lines run north (canal) to south (Hill 60); north of the canal only the part
needed for the 22 Apr French sector is drawn.

Method: 15 villages pin the plate to OSM points (affine). Each line is snapped
between waypoints set by eye on the heavy-symbol mask (thin roads and streams
removed by an opening), so the route follows the printed symbols between
waypoints. Which symbols belong to which date was read from close-ups and
checked against the narrative (vol. I chapters on 2nd Ypres); several stretches
where lines run together are uncertain and carry a lower confidence.

Run: python geo/work/ypres15-series.py   (from the project root)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
import numpy as np  # noqa: E402
from scipy import ndimage as ndi  # noqa: E402

import plates  # noqa: E402

PLATE = ROOT / "pilot/scans/boh-1915-1/plates/eB.png"
SERIES = "ypres-1915-gas"

CONTROL = [  # plate pixel (centre of village symbol) -> OSM point
    ("Poelkapelle", (1245, 476), (2.9572108, 50.9179465)),
    ("Langemark", (1000, 631), (2.9183672, 50.9135381)),
    ("Passendale", (1707, 912), (3.0203891, 50.9003015)),
    ("Pilkem", (767, 912), (2.8887056, 50.9003175)),
    ("Boezinge", (524, 995), (2.8556799, 50.8961176)),
    ("Sint-Juliaan", (1090, 1138), (2.9372489, 50.8901779)),
    ("Zonnebeke", (1481, 1571), (2.9874678, 50.8731885)),
    ("Wieltje", (1000, 1548), (2.9175338, 50.8706884)),
    ("Vlamertinge", (276, 1917), (2.8218204, 50.8553795)),
    ("Zillebeke", (1024, 2381), (2.9224029, 50.8346385)),
    ("Geluveld", (1536, 2381), (2.9944002, 50.8345167)),
    ("Beselare", (1750, 2060), (3.0244208, 50.84815)),
    ("Brielen", (476, 1590), (2.8475388, 50.8689046)),
    ("Broodseinde", (1576, 1448), (3.0021847, 50.8755899)),
    ("Ieper", (714, 2048), (2.8846047, 50.8521947)),
]

# Shared stretches, reused so identical ground is identical in every line.
ORIGINAL_EAST = [(1230, 785), (1300, 825), (1360, 890), (1430, 980), (1480, 1060), (1520, 1150),
                 (1555, 1250), (1590, 1340), (1595, 1450), (1590, 1600), (1580, 1760), (1565, 1880),
                 (1540, 1990), (1480, 2120), (1420, 2260), (1360, 2400), (1300, 2540), (1220, 2610),
                 (1120, 2650)]
CANAL_TO_MAUSER = [(560, 1000), (630, 1150), (690, 1240), (780, 1295), (900, 1305), (1000, 1290)]
HOOGE_SOUTH = [(1150, 2170), (1175, 2300), (1180, 2400), (1170, 2500), (1150, 2600), (1120, 2650)]

LINES = {
    "1915-04-22": dict(label="Line on 22 April (before the gas)", confidence=0.7,
                       wp=[(470, 440), (505, 505), (560, 500), (620, 535), (665, 548), (710, 505),
                           (780, 482), (860, 490), (930, 500), (1000, 490), (1060, 515), (1130, 630),
                           (1170, 720)] + ORIGINAL_EAST),
    "1915-04-23": dict(label="New line on 23 April", confidence=0.5,
                       wp=[(305, 470), (330, 540), (360, 610), (390, 690), (430, 770), (480, 880)]
                       + CANAL_TO_MAUSER[:-1] + [(960, 1255), (1040, 1180), (1080, 1100), (1110, 990),
                                                 (1140, 900), (1170, 810)] + ORIGINAL_EAST),
    "1915-04-30": dict(label="New line on 30 April", confidence=0.5,
                       wp=[(380, 520), (400, 600), (430, 700), (470, 800)] + CANAL_TO_MAUSER
                       + [(1100, 1290), (1180, 1260), (1250, 1240), (1300, 1175), (1400, 1125),
                          (1480, 1060)] + ORIGINAL_EAST[5:]),
    "1915-05-04": dict(label="New line on 4 May", confidence=0.5,
                       wp=[(380, 520), (400, 600), (430, 700), (470, 800)] + CANAL_TO_MAUSER
                       + [(1050, 1400), (1100, 1500), (1170, 1620), (1185, 1750), (1200, 1900),
                          (1200, 2050)] + HOOGE_SOUTH),
    "1915-05-13": dict(label="New line on 13 May", confidence=0.5,
                       wp=[(380, 520), (400, 600), (430, 700), (470, 800)] + CANAL_TO_MAUSER
                       + [(1010, 1400), (1040, 1520), (1060, 1650), (1070, 1800), (1080, 1950),
                          (1150, 2050)] + HOOGE_SOUTH),
    "final": dict(label="Final line (after 25 May)", confidence=0.6,
                  wp=[(380, 520), (400, 600), (430, 700), (470, 800), (560, 1000), (650, 1110),
                      (700, 1200), (760, 1270), (860, 1300), (880, 1380), (920, 1470), (990, 1560),
                      (1040, 1700), (1060, 1900), (1120, 2060)] + HOOGE_SOUTH),
}


YPRES_PX = (714, 2048)  # rays for ground lost point back toward Ypres (Allied rear)
MAX_LOSS_KM = 5.0  # longer rays have crossed a gap and met the far side of the salient

# Each attack: the line before it, the next dated line after it, and its rows as
# stretches of the before-line, north to south (plate points; cut at the nearest
# traced point). A bound may be ("frac", x): that share of the way along.
ATTACKS = {
    "ypres15-0422": dict(
        title="Ypres, 22 April 1915", before="1915-04-22", after="1915-04-23",
        lede="The first cloud-gas attack. Chlorine was released against two French divisions between "
             "the canal at Steenstraat and the Poelcappelle road. The map shows their front before "
             "the gas and the Allied line the next day.",
        rows=[("f87", (470, 440), "87th Fr.", "French front 5 miles; 87th Division the left two-thirds, "
                                               "to the canal at Steenstraat (source geography)"),
              ("f45", ("frac", 2 / 3), "45th Fr.", "45th Division the right third, about Langemarck"),
              ("end", (1110, 575), None, "Poelcappelle road: junction with the Canadians")]),
    "ypres15-0424": dict(
        title="St. Julien, 24 April 1915", before="1915-04-23", after="1915-04-30",
        lede="Gas against the apex of the Canadian line north-east of St. Julien. The next line Sketch B "
             "gives is 30 April, so the change shown includes the fighting of 25-29 April.",
        rows=[("c3", (1080, 1100), "3rd Cdn", "3rd Canadian Brigade: St. Julien to the apex (bounds read "
                                              "from the sketch, uncertain)"),
              ("c2", (1300, 825), "2nd Cdn", "2nd Canadian Brigade: apex towards Gravenstafel"),
              ("end", (1480, 1060), None, "Right of the 2nd Canadian Brigade near Berlin Wood (uncertain)")]),
    "ypres15-0501": dict(
        title="Hill 60, 1 May 1915", before="1915-04-30", after="1915-05-04",
        lede="Gas on a quarter-mile front against the 15th Brigade at Hill 60. Sketch B shows the line "
             "here unchanged between 30 April and 4 May.",
        rows=[("b15", (1170, 2632), "15th Bde", "Gas front a quarter of a mile at Hill 60"),
              ("end", (1120, 2650), None, "Hill 60")]),
    "ypres15-0508": dict(
        title="Frezenberg, 8 May 1915", before="1915-05-04", after="1915-05-13",
        lede="The attack on Frezenberg ridge. The next line Sketch B gives is 13 May, so the change "
             "includes the fighting of 9-12 May.",
        rows=[("d28", (1000, 1290), "28th", "Mouse Trap Farm to Bellewaarde ridge"),
              ("d27", (1200, 2060), "27th", "80th Brigade: 1,200 yards on Bellewaarde ridge and in Hooge woods"),
              ("end", (1155, 2175), None, "Hooge")]),
    "ypres15-0524": dict(
        title="Bellewaarde, 24 May 1915", before="1915-05-13", after="final",
        lede="Gas on a front of 4 1/2 miles from just short of Turco Farm to just south of Hooge. "
             "The after line is Sketch B's final line.",
        rows=[("d04", (850, 1300), "4th", "10th Brigade covering Wieltje up to Mouse Trap Farm; "
                                         "gas front began just short of Turco Farm"),
              ("d28", (1060, 1640), "28th", "85th Brigade across the railway and the Zonnebeke road"),
              ("cav1", (1080, 1960), "1st Cav", "1st Cavalry Division astride the Menin Road east of Hooge"),
              ("end", (1160, 2230), None, "Just south of Hooge")]),
}


def heavy_mask(mask: np.ndarray, open_px: int = 5) -> np.ndarray:
    """Keep heavy symbols (dashes, dots, solid lines); drop hairline roads."""
    return ndi.binary_opening(mask, structure=np.ones((open_px, open_px), bool))


def main(check: str | None = None):
    M, res = plates.fit([dict(name=n, px=p, lonlat=g) for n, p, g in CONTROL])
    m = plates.load(str(PLATE))
    hv = heavy_mask(m)
    traced = {}
    for date, spec in LINES.items():
        path = plates.trace(hv, spec["wp"], 7)
        traced[date] = plates.simplify(path, 2.0)
    feats = []
    for date, spec in LINES.items():
        feats.append(dict(type="Feature",
                          geometry=dict(type="LineString", coordinates=plates.to_lonlat(M, traced[date])),
                          properties=dict(kind="front", side="allied", time=date, label=spec["label"],
                                          source="boh-i sketch B", method="traced",
                                          confidence=spec["confidence"])))
    for name, px, g in CONTROL:
        feats.append(dict(type="Feature", geometry=dict(type="Point", coordinates=list(g)),
                          properties=dict(kind="place", name=name, source="OSM")))
    meta = dict(series_id=SERIES, crs="EPSG:4326",
                georef=dict(plate="eB", control_points=len(CONTROL),
                            residual_m=[round(r) for r in res],
                            metres_per_px=round(plates.metres_per_px(M, 50.87), 2)))
    out = ROOT / "geo" / "ypres15-series.geojson"
    out.write_text(json.dumps(dict(type="FeatureCollection", properties=meta, features=feats), indent=1),
                   encoding="utf-8")
    if check:
        plates.overlay(str(PLATE), {d: traced[d] for d in LINES}, check,
                       points=[(p[0], p[1], n[:4]) for n, p, _ in CONTROL], scale=0.5)
    print(json.dumps(meta))
    per_attack(M, res, traced)
    return traced


def per_attack(M, res, traced):
    from nmac import geo

    toward = plates.to_lonlat(M, [YPRES_PX])[0]
    label = {k: v["label"] for k, v in LINES.items()}
    cdir = ROOT / "geo" / "candidates"
    cdir.mkdir(exist_ok=True)
    for aid, a in ATTACKS.items():
        before, after = traced[a["before"]], traced[a["after"]]
        arr = np.array(before)
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(arr, axis=0).T))]

        def cut(b, prev):
            if b[0] == "frac":
                return prev  # resolved below
            return int(np.hypot(*(arr - np.array(b)).T).argmin())

        idx = [cut(b, None) for _, b, _, _ in a["rows"]]
        for i, (_, b, _, _) in enumerate(a["rows"]):
            if b[0] == "frac":
                s = L[idx[i - 1]] + b[1] * (L[idx[i + 1]] - L[idx[i - 1]])
                idx[i] = int(np.abs(L - s).argmin())
        before_ll = plates.to_lonlat(M, before)
        after_ll = plates.to_lonlat(M, after)
        f = geo.frame_for(before_ll, after_ll)
        feats = [dict(type="Feature", geometry=dict(type="LineString",
                                                    coordinates=before_ll[idx[0]: idx[-1] + 1]),
                      properties=dict(kind="front", side="allied", time=a["before"],
                                      label=label[a["before"]], source="boh-i sketch B",
                                      method="traced", confidence=LINES[a["before"]]["confidence"]))]
        cands = {}
        for i in range(len(a["rows"]) - 1):
            row, _, short, note = a["rows"][i]
            cid = f"{aid}-{row}"
            start = before_ll[idx[i]: idx[i + 1] + 1]
            if start == after_ll or LINES[a["before"]]["wp"] == LINES[a["after"]]["wp"]:
                night = start
            else:
                # depth is measured against the whole later line; the drawn
                # stretch is the part the depth rays meet
                night = (geo.clip_by_rays(start, after_ll, toward, f, max_km=MAX_LOSS_KM)
                         or geo.clip_between(after_ll, start[0], start[-1], f))
            m = geo.sector_measures(start, toward, after=after_ll, max_km=MAX_LOSS_KM)
            conf = min(LINES[a["before"]]["confidence"], LINES[a["after"]]["confidence"])
            cands[cid] = dict(m, night_note=f"{label[a['after']]} (Sketch B); depth is measured back "
                                            f"toward Ypres to the first crossing of that line.",
                              bounds_note=note)
            feats.append(dict(type="Feature", geometry=dict(type="LineString", coordinates=start),
                              properties=dict(kind="sector_start", case_id=cid, short=short,
                                              time=a["before"], source="boh-i sketch B",
                                              method="traced", confidence=LINES[a["before"]]["confidence"],
                                              note=note)))
            feats.append(dict(type="Feature", geometry=dict(type="LineString", coordinates=night),
                              properties=dict(kind="sector_night", case_id=cid, time=a["after"],
                                              source="boh-i sketch B", method="traced", confidence=conf,
                                              note=cands[cid]["night_note"])))
        for name, px, g in CONTROL:
            feats.append(dict(type="Feature", geometry=dict(type="Point", coordinates=list(g)),
                              properties=dict(kind="place", name=name, source="OSM")))
        view = dict(
            title=a["title"], page_title=a["title"].replace(",", "").replace(" 1915", "") + " Map",
            lede=a["lede"], basis="defender", rows_heading="Formations, north to south",
            keyframes=[dict(label=label[a["before"]], short=_short(a["before"]), source="BOH 1915 vol. I, Sketch B"),
                       dict(label=label[a["after"]], short=_short(a["after"]), source="BOH 1915 vol. I, Sketch B")],
            underlay=dict(plate="pilot/scans/boh-1915-1/plates/eB.png", crop=[280, 380, 1800, 2860],
                          control=[[n, list(p), list(g)] for n, p, g in CONTROL],
                          source="BOH 1915 vol. I, Sketch B (archive.org scan)"),
            interpolated_note="Only the dated lines on Sketch B are known. Anything between them is a "
                              "straight blend, drawn so the change is easy to see.",
            method=["Both lines are traced from Sketch B, \"Ypres, 1915: the stages of the battle\", "
                    "which draws the Allied line on six dates by dash pattern. Which pattern is which "
                    "line was read from close-ups and checked against the narrative.",
                    "Rows are cut from the earlier line at points given in the sources; the later line "
                    "is cut to match by nearest points. Depth here is ground lost, measured back toward "
                    "Ypres."],
            accuracy=[f"Sketch B is pinned to {len(CONTROL)} villages; the pins miss by "
                      f"{min(round(r) for r in res)}-{max(round(r) for r in res)} m.",
                      "The scan squeezed this fold-out map unevenly: one pixel is about 5.4 m north-south "
                      "and 9.7 m east-west. The fit allows for that. Both lines come from the same plate, "
                      "so depths do not carry the pinning error.",
                      "Where several dated lines run together the line identity is uncertain; those "
                      "lines carry confidence 0.5."])
        meta = dict(attack_id=aid, crs="EPSG:4326", view=view,
                    georef=dict(plate="eB", control_points=len(CONTROL), residual_m=[round(r) for r in res],
                                metres_per_px=round(plates.metres_per_px(M, 50.87), 2)))
        (ROOT / "geo" / f"{aid}.geojson").write_text(
            json.dumps(dict(type="FeatureCollection", properties=meta, features=feats), indent=1), encoding="utf-8")
        (cdir / f"{aid}.json").write_text(json.dumps(dict(meta=meta, rows=cands), indent=2), encoding="utf-8")
        for cid, c in cands.items():
            print(cid, {k: v for k, v in c.items() if not k.endswith("note")})


def _short(date: str) -> str:
    if date == "final":
        return "Final line"
    import datetime as dt
    d = dt.date.fromisoformat(date)
    return f"{d.day} {d.strftime('%b')}"


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "geo" / "work" / "ypres15-series-check.png"))
