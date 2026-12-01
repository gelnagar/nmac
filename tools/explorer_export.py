"""Data for the scenario explorer page (out/explorer/model.json).

  python tools/explorer_export.py [--boot 60]

Exports what the page needs to run the simulator in the browser:
  fixed      the Stage 1 constants (sim.Fixed)
  fits       primary-fit parameters, erosion fixed 0.5 (D9) and fitted
  boot       parameter sets from a campaign bootstrap of the fixed fit,
             for the uncertainty band
  cases      the complete historical rows: features, outcome, and the
             Python model's prediction (the page's own check)
  checks     Python predictions for a few set scenarios, so the JS port
             can be compared against them
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np  # noqa: E402

from nmac.assemble import load_cases  # noqa: E402
from nmac.casebase import CaseBase  # noqa: E402
from nmac.links import inputs_from_features  # noqa: E402
from nmac.models import Obs, SimModel  # noqa: E402
from nmac.sim import Fixed, simulate_replicates  # noqa: E402
from nmac.window import Reference, effective_window  # noqa: E402

KAPPA_C = 0.5


def _fit(args):
    rows, arrs, seed = args
    m = SimModel("decay", seed=seed, kappa_c_fixed=KAPPA_C).fit(rows, Obs(*arrs))
    return asdict(m.params_)


def predict(params, rows, n_rep=2000, seed=7):
    from nmac.sim import Params
    out = simulate_replicates(Params(**params), inputs_from_features(rows), seed, n_rep,
                              Fixed(n_steps=100))
    return dict(p_broke=out.broke.mean(0).round(3).tolist(),
                p_exploited=out.exploited.mean(0).round(3).tolist(),
                depth_median=np.median(out.depth_km, 0).round(2).tolist())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--boot", type=int, default=60)
    a = ap.parse_args()
    cases = load_cases(ROOT)
    base = CaseBase.from_cases(cases)
    fits = {}
    for k, kw in (("fixed", dict(kappa_c_fixed=KAPPA_C)), ("fitted", {})):
        m = SimModel("decay", seed=0, **kw).fit(base.rows, base.obs)
        fits[k] = asdict(m.params_)
        w = effective_window(m.params_, Reference())
        fits[k + "_window_months"] = None if np.isnan(w.months) else round(float(w.months), 2)
    camps = np.unique(base.campaigns)
    by = {c: np.flatnonzero(base.campaigns == c) for c in camps}
    rng = np.random.default_rng(0)
    tasks = []
    for b in range(a.boot):
        idx = np.concatenate([by[c] for c in rng.choice(camps, len(camps), replace=True)])
        o = base.obs
        tasks.append(([base.rows[i] for i in idx],
                      (o.depth_km[idx], o.broke[idx], o.exploited[idx], None), 1 + b))
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) - 1)) as ex:
        boot = list(ex.map(_fit, tasks))
    pred = predict(fits["fixed"], base.rows)
    rows = []
    for i, c in enumerate(cases):
        f = base.rows[i]
        rows.append(dict(id=c.case_id, name=base.names[i], date=str(c.date),
                         campaign=str(getattr(c, "campaign_id", base.campaigns[i])), kind=str(base.kinds[i]),
                         features={k: f[k] for k in ("method", "months_since_first_use", "warning",
                                                     "countermeasures", "force_ratio",
                                                     "reserves_in_reach", "objective_depth_km")},
                         observed=dict(broke=bool(base.obs.broke[i]),
                                       exploited=bool(base.obs.exploited[i]),
                                       depth_km=round(float(base.obs.depth_km[i]), 2)),
                         model=dict(p_broke=pred["p_broke"][i], p_exploited=pred["p_exploited"][i],
                                    depth_median=pred["depth_median"][i])))
    checks = []
    for fr, tau, w, cm, res, od in ((1.5, 0, 0, 0, 1, 8), (1.5, 6, 0, 0, 1, 8), (3, 0, 3, 3, 3, 3),
                                    (1.0, 0, 0, 0, 0, 2), (2.5, 12, 1, 2, 2, 5)):
        r = dict(method="chemical", months_since_first_use=tau, warning=w, countermeasures=cm,
                 force_ratio=fr, reserves_in_reach=res, objective_depth_km=od)
        checks.append(dict(input=r, python=predict(fits["fixed"], [r], n_rep=20000)))
    out = ROOT / "out" / "explorer"
    out.mkdir(parents=True, exist_ok=True)
    (out / "model.json").write_text(json.dumps(dict(
        fixed={k: v for k, v in asdict(Fixed(n_steps=100)).items()}, fits=fits, boot=boot,
        reference=asdict(Reference()), cases=rows, checks=checks,
        note=(f"Pilot 2 fit, {len(base)} rows, {len(camps)} campaigns, "
              f"{sum(str(k) == 'control' for k in base.kinds)} controls. Pass test: STOP (out/pass-test.json).")), indent=1),
        encoding="utf-8")
    print("fits", fits, "boot", len(boot))


if __name__ == "__main__":
    main()
