"""Pilot-2 pass test (pilot/PILOT.md, pre-registered 2026-11-18). Run once, on the frozen rows.

  python tools/pass_test.py      -> out/pass-test.json

Rule, fixed in this file before the first run (2026-11-28):
  (a) Each sim version (erosion fixed, erosion fitted) beats force ratio only in leave-campaigns-out CV:
      mean per-campaign loss difference (force ratio minus sim) greater than one SE of that paired
      difference across campaigns (folds, the independent units).
  (b) The fixed-erosion and fitted-erosion windows agree within a factor of 2 (both finite).
  PASS only if (a) and (b) both hold; otherwise STOP for the window question.
Refuses to run if the frozen case files changed (sha256 in data/frozen/pilot2.json).
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
import numpy as np  # noqa: E402

from nmac.assemble import load_cases  # noqa: E402
from nmac.casebase import CaseBase  # noqa: E402
from nmac.evaluate import grouped_cv  # noqa: E402
from pl5 import KAPPA_C, fit_report, models  # noqa: E402

FR, FIX, FREE = "Force ratio only", f"Sim, erosion fixed {KAPPA_C}", "Sim, erosion fitted"


def main(boot=200, seed=0):
    frozen = json.loads((ROOT / "data" / "frozen" / "pilot2.json").read_text(encoding="utf-8"))
    h = hashlib.sha256()
    for r in frozen["rows"]:
        h.update((ROOT / "data" / "cases" / f"{r}.json").read_bytes())
    if h.hexdigest() != frozen["cases_sha256"]:
        sys.exit("frozen case files changed: refusing to run")
    rows = set(frozen["rows"])
    base = CaseBase.from_cases([c for c in load_cases(ROOT) if c.case_id in rows])
    assert sorted(base.ids) == sorted(rows), "frozen rows missing from the case base"

    rep = fit_report(base, boot, seed)
    ms = models(seed)
    cv = {k: grouped_cv(ms[k], base.rows, base.obs, base.campaigns) for k in (FR, FIX, FREE)}
    a = {}
    for k in (FIX, FREE):
        d = cv[FR].fold_loss - cv[k].fold_loss
        se = float(d.std(ddof=1) / np.sqrt(len(d)))
        a[k] = dict(diff=round(float(d.mean()), 3), se=round(se, 3), folds=len(d),
                    holds=bool(d.mean() > se))
    wf, ww = rep["window"]["fixed"]["months"], rep["window"]["fitted"]["months"]
    ratio = (max(wf, ww) / min(wf, ww)) if wf and ww else None
    b = dict(fixed=wf, fitted=ww, ratio=None if ratio is None else round(ratio, 2),
             holds=bool(ratio is not None and ratio <= 2))
    ok = all(v["holds"] for v in a.values()) and b["holds"]
    res = dict(rule=__doc__.split("Rule,")[1].split("Refuses")[0].strip(), rows=sorted(rows),
               cases_sha256=frozen["cases_sha256"], condition_a=a, condition_b=b,
               verdict="PASS" if ok else "STOP", report=rep)
    (ROOT / "out" / "pass-test.json").write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    print(rep["n"], "rows", rep["campaigns"], "campaigns", rep["kinds"])
    for name, v in rep["cv"].items():
        print(f"   {name:28} {v['loss']:.3f} ±{v['se']:.3f}")
    print("(a)", a)
    print("(b)", b, "window detail", rep["window"])
    print("VERDICT", res["verdict"])


if __name__ == "__main__":
    main()
