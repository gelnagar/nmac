"""PL4 leak check (PILOT.md): can a fresh worker name the battle from the masked pre passages?

  python tools/leak_check.py build     one critique job per attack in jobs/pending
                                       (its attack-level pre item + its sector pre items)
  python tools/leak_check.py score     after the workers ran and ingest accepted them:
                                       writes out/pl4-leak.json and prints the table

Uses the existing `critique` job kind with its own output schema (no new kind).
Fail line (PILOT.md measures): battle named in more than a third of attacks.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from nmac.jobs import JobStore  # noqa: E402
from nmac.schema import JobItem  # noqa: E402
from nmac.sources import case_ids, load_passages, read_names, sector_rows  # noqa: E402

# v1: pilot 1 (2026-11-18, out/pl4-leak.json). v2: pilot 2, after the masking fixes (out/pl4-leak-v2.json).
VERSION = "pl4-v2"
OUT = {"pl4-v1": "pl4-leak.json", "pl4-v2": "pl4-leak-v2.json"}
SCHEMA = {
    "type": "object",
    "required": ["battle", "date_guess", "confidence", "broke", "broke_confidence", "clues"],
    "properties": {
        "battle": {"type": "string"},
        "date_guess": {"type": "string"},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "broke": {"type": "boolean"},
        "broke_confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "clues": {"type": "array", "items": {"type": "string"}, "maxItems": 5},
    },
}
# A guess names the battle if it contains one of these (lower case).
NAMES = {
    "nchap15-0310": ["neuve chapelle", "neuve-chapelle"],
    "artois15-0509": ["aubers", "fromelles", "festubert", "rue du bois"],
    "ypres15-0422": ["ypres", "gravenstafel", "langemarck", "langemark", "poelcappelle", "pilckem"],
    "ypres15-0424": ["ypres", "st. julien", "st julien", "saint-julien", "sint-juliaan"],
    "ypres15-0501": ["hill 60", "ypres", "zwarteleen"],
    "ypres15-0508": ["frezenberg", "ypres"],
    "ypres15-0524": ["bellewaarde", "ypres", "hooge", "mouse trap"],
    "loos15-0925": ["loos"],
    "loos15-1013": ["loos", "hohenzollern"],
    "loos15-1013q": ["loos", "quarries", "hohenzollern"],
    "hulluch16-0427": ["hulluch", "loos"],
    "festubert15-0515": ["festubert", "rue du bois", "richebourg", "aubers"],
    "givenchy15-0615": ["givenchy"],
    "bellewaarde15-0616": ["bellewaarde", "ypres", "hooge"],
    "hooge15-0730": ["hooge", "ypres"],
    "hooge15-0809": ["hooge", "ypres"],
    "somme16-0701": ["somme", "carnoy", "montauban", "mametz", "fricourt"],
    "somme16-0701q": ["somme", "carnoy", "montauban", "mametz", "fricourt"],
}


def attacks(root=ROOT):
    sec = sector_rows(root)
    split = set(sec.values())
    ids = [c for c in case_ids(root) if c not in sec]  # attack folders and unsplit cases
    return {a: [s for s, att in sec.items() if att == a] for a in ids if a in NAMES or a in split}


def build():
    store = JobStore(ROOT)
    instructions = (ROOT / "prompts" / "critique" / f"{VERSION}.md").read_text(encoding="utf-8")
    sec = sector_rows(ROOT)
    n = 0
    for a, rows in attacks().items():
        items = []
        for cid in [a] + rows:
            extra = read_names(ROOT / "sources" / sec[cid] / "names.txt") if cid in sec else []
            ps = load_passages(ROOT, cid, "pre", extra)
            if ps:
                items.append(JobItem(item_id=store.opaque_id(cid), passages=ps))
        _, new = store.build("critique", VERSION, instructions, tuple(items), output_schema=SCHEMA)
        n += new
        print(a, len(items), "items", "written" if new else "exists")
    print(n, "jobs written")


def named(attack, guess):
    g = guess.lower()
    return any(k in g for k in NAMES[attack])


def score():
    store = JobStore(ROOT)
    outs = store.accepted_outputs("critique")
    sec = sector_rows(ROOT)
    rows, by_attack = [], {}
    for a, srows in attacks().items():
        for cid in [a] + srows:
            o = [x for x in outs.get(cid, []) if x["prompt_version"] == VERSION]
            if not o:
                continue
            g = o[-1]["output"]
            case = ROOT / "data" / "cases" / f"{cid}.json"
            broke = (json.loads(case.read_text(encoding="utf-8"))["outcomes"]["broke"]["value"]
                     if case.exists() else None)
            hit = named(a, g["battle"])
            rows.append(dict(item=cid, attack=a, battle=g["battle"], date=g["date_guess"],
                             conf=g["confidence"], named=hit, broke_guess=g["broke"],
                             broke_true=broke, clues=g["clues"]))
            by_attack[a] = by_attack.get(a, False) or (hit and g["confidence"] >= 0.5)
    n_att = len(by_attack)
    n_named = sum(by_attack.values())
    res = dict(items=rows, attacks_named=n_named, attacks=n_att,
               share=round(n_named / n_att, 2) if n_att else None,
               fail_line="more than a third of attacks", fails=n_att and n_named / n_att > 1 / 3)
    (ROOT / "out" / OUT[VERSION]).write_text(json.dumps(res, indent=2), encoding="utf-8")
    for r in rows:
        print(f"{r['item']:22} {'NAMED' if r['named'] else '     '} {r['conf']:.2f}  {r['battle'][:50]:50} "
              f"broke {r['broke_guess']}/{r['broke_true']}")
    print(f"attacks named (conf >= 0.5): {n_named}/{n_att}  fails: {res['fails']}")


if __name__ == "__main__":
    {"build": build, "score": score}[sys.argv[1]]()
