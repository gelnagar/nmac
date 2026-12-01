"""Post-hoc sensitivity check: Loos counted as one case (not part of the pre-registered test).

  python tools/sensitivity.py      -> out/sensitivity.json

Seven of the 18 frozen rows come from Loos (six from 25 September, one from 13 October). Here the fit is repeated
seven times, each time keeping one Loos row and dropping the other six, so Loos weighs as one case. The same two
fits as the pass test are reported (countermeasure erosion fixed and fitted), with the same reference attack and
the same condition (b): the two windows must agree within a factor of 2.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from nmac.assemble import load_cases  # noqa: E402
from nmac.casebase import CaseBase  # noqa: E402
from pl5 import fit_report  # noqa: E402


def main():
    rows = json.loads((ROOT / "data" / "frozen" / "pilot2.json").read_text(encoding="utf-8"))["rows"]
    cases = [c for c in load_cases(ROOT) if c.case_id in set(rows)]
    loos = sorted(r for r in rows if r.startswith("loos15-"))
    runs = []
    for keep in loos:
        sub = [c for c in cases if not c.case_id.startswith("loos15-") or c.case_id == keep]
        rep = fit_report(CaseBase.from_cases(sub), 0)
        wf, ww = rep["window"]["fixed"]["months"], rep["window"]["fitted"]["months"]
        ratio = round(max(wf, ww) / min(wf, ww), 2) if wf and ww else None
        runs.append(dict(kept=keep, rows=len(sub), fixed=wf, fitted=ww, ratio=ratio,
                         agree=bool(ratio is not None and ratio <= 2)))
        print(keep, len(sub), wf, ww, ratio)
    attackers = {"German": sorted(r for r in rows if r.startswith("ypres15-")),
                 "British": sorted(r for r in rows if not r.startswith("ypres15-"))}
    out = dict(note=__doc__.strip().split("\n\n", 1)[1].replace("\n", " "), loos_rows=loos, runs=runs,
               agree=sum(r["agree"] for r in runs), attacker_rows={k: len(v) for k, v in attackers.items()},
               german_rows=attackers["German"])
    (ROOT / "out" / "sensitivity.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"windows agree within 2x in {out['agree']} of {len(runs)} runs; attacker rows {out['attacker_rows']}")


if __name__ == "__main__":
    main()
