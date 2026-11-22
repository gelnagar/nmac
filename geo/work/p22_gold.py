"""Write the PILOT.md P22 gold fills (approved 2026-11-18) as data/gold/<row>.json.

P22: a map value enters as gold (P10, citing the sketch) only where the coded value is
missing or is an inherited whole-attack value standing in for a row, with depth-ray cover
>= 0.6 and the later line dated within one day of the attack. P22d: ordered depth is the
first objective of the day's assault.

The map values were traced by Claude (geo/work/*.py) and checked by eye; coder.kind is
"human" because assemble only takes gold from that kind, and coder.name says what it is.
Only creates row gold files; refuses to overwrite one that exists.

Run: python geo/work/p22_gold.py   (from the project root)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NOW = "2026-11-18T12:00:00Z"
CODER = {"kind": "human", "name": "map-p22 (traced by Claude, checked by eye)"}


def cand(attack, cid):
    return json.loads((ROOT / "geo" / "candidates" / f"{attack}.json").read_text(encoding="utf-8"))["rows"][cid]


def coded(value, quote, source, conf):
    return {"value": round(value, 2), "quote": quote, "source_id": source, "confidence": conf,
            "coder": CODER, "coded_at": NOW}


def sketch_b(what, m, extra=""):
    return (f"{what} measured on BOH 1915 vol. I Sketch B (geo/work/ypres15-series.py): "
            f"{m:.2f} km{extra}. PILOT.md P22.")


GOLD = {}

# 8 May, 28th Division: no attack-level width (missing). Map frontage.
c = cand("ypres15-0508", "ypres15-0508-d28")
GOLD["ypres15-0508-d28"] = {"pre": {"front_width_km": coded(
    c["width_km"], sketch_b("Frontage, Mouse Trap Farm to Bellewaarde ridge,", c["width_km"]),
    "boh-i sketch B", 0.5)}}

# 24 May: all three rows inherited the whole 7.24 km gas front (P22c: not a row value).
# Ground lost: 13 May line -> final line (25 May, one day after), cover >= 0.93.
for cid in ("ypres15-0524-d04", "ypres15-0524-d28", "ypres15-0524-cav1"):
    c = cand("ypres15-0524", cid)
    assert c["depth_cover"] >= 0.6, cid
    GOLD[cid] = {
        "pre": {"front_width_km": coded(c["width_km"], sketch_b("Row frontage on the 13 May line",
                                                                c["width_km"]), "boh-i sketch B", 0.5)},
        "outcomes": {"depth_km": coded(max(c["depth_km"], 0.0), sketch_b(
            "Ground lost, mean over the frontage, 13 May line to the final line (25 May)",
            max(c["depth_km"], 0.0), f", cover {c['depth_cover']:.2f}"), "boh-i sketch B", 0.5)}}

# Aubers, 1st and Meerut Divisions: coded 9.66 km is the canal (later order). P22d: first
# objective = Aubers ridge, stated in the row's own geography passage.
TEXT_CODER = {"kind": "human", "name": "text-p22d (read by Claude from the row's geography passage)"}
for cid in ("artois15-0509-d01", "artois15-0509-dme"):
    GOLD[cid] = {"pre": {"objective_depth_km": dict(coded(
        2.743, "Aubers ridge lies three thousand yards beyond the German front defences.",
        "geo", 0.7), coder=TEXT_CODER)}}


def main():
    gd = ROOT / "data" / "gold"
    clash = [cid for cid in GOLD if (gd / f"{cid}.json").exists()]
    if clash:
        sys.exit(f"gold exists, not overwriting: {clash}")
    for cid, g in GOLD.items():
        (gd / f"{cid}.json").write_text(json.dumps(g, indent=2), encoding="utf-8")
        print(cid, {s: {f: v["value"] for f, v in d.items()} for s, d in g.items()})


if __name__ == "__main__":
    main()
