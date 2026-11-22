"""Why is lambda estimated too high? Diagnostic study.

The loss profile (large N, other parameters at truth) is minimised at the
true lambda, so the objective is consistent. This script separates the
remaining suspects by changing one thing at a time on the same datasets:

  joint          the Stage-1 fit as is (5 free parameters)
  lam_only       other parameters fixed at truth, 1-D search over lambda
  joint_hard     same fit, much more search effort (is it the optimiser?)
  joint_clean    same fit on features without coding noise
  joint_bigN     same fit, 8x the data (does the bias vanish with N?)

    python -m nmac.bias_study --out out
"""
from __future__ import annotations

import csv
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar

from .links import inputs_from_features
from .models import SimModel
from .recovery import TRUE, synthesize
from .sim import Params

N_BASE = 200
CONDITIONS = ("joint", "lam_only", "joint_hard", "joint_clean", "joint_bigN")

# Round 2: candidate fixes, same datasets as "joint".
#   multistart       polish the 5 best search points instead of 1
#   psi_fixed        panic parameter held at its true value (0.6)
#   psi_fixed_wrong  panic parameter held at half its true value (0.3)
#   casualty         casualty-ratio term added to the fitting objective
#   casualty_multi   both
# Observed casualty ratios get lognormal noise (sd 0.3): real figures are rough.
FIXES = ("joint", "multistart", "psi_fixed", "psi_fixed_wrong", "casualty",
         "casualty_multi")
FIX_KW = {
    "multistart": dict(n_polish=5, max_iter=150),
    "psi_fixed": dict(fixed_params={"psi": TRUE.psi}),
    "psi_fixed_wrong": dict(fixed_params={"psi": TRUE.psi / 2}),
    "casualty": dict(w_casualty=1.0),
    "casualty_multi": dict(w_casualty=1.0, n_polish=5, max_iter=150),
}
FIELDS = ["condition", "trial", "lam", "phi0", "psi", "kappa_w", "kappa_c", "loss"]


def _task(args):
    cond, trial = args
    seed = 7919 * (trial + 1)
    n = N_BASE * 8 if cond == "joint_bigN" else N_BASE
    p_flip = 0.0 if cond == "joint_clean" else 0.15
    data = synthesize(n, "decay", np.random.default_rng(seed), p_flip)
    rows = data.rows_true if cond == "joint_clean" else data.rows_coded
    if cond in FIX_KW:
        from .models import Obs
        noise = np.exp(np.random.default_rng(seed + 1).normal(0, 0.3, len(rows)))
        obs = Obs(data.obs.depth_km, data.obs.broke, data.obs.exploited,
                  data.obs.casualty_ratio * noise)
        m = SimModel("decay", seed=seed, **FIX_KW[cond]).fit(rows, obs)
        p = m.params_
        return {"condition": cond, "trial": trial, "lam": p.lam, "phi0": p.phi0,
                "psi": p.psi, "kappa_w": p.kappa_w, "kappa_c": p.kappa_c,
                "loss": m.train_loss_}
    if cond == "lam_only":
        m = SimModel("decay", seed=seed)
        x = inputs_from_features(rows)
        f = lambda u: m.fit_loss(Params(float(np.exp(u)), TRUE.phi0, TRUE.psi,
                                        TRUE.kappa_w, TRUE.kappa_c), x, data.obs)
        res = minimize_scalar(f, bounds=(np.log(0.02), np.log(10.0)), method="bounded",
                              options={"xatol": 1e-3})
        p = Params(float(np.exp(res.x)), TRUE.phi0, TRUE.psi, TRUE.kappa_w, TRUE.kappa_c)
        loss = float(res.fun)
    else:
        kw = dict(n_search=300, max_iter=600, n_rep=64) if cond == "joint_hard" else {}
        m = SimModel("decay", seed=seed, **kw).fit(rows, data.obs)
        p, loss = m.params_, m.train_loss_
    return {"condition": cond, "trial": trial, "lam": p.lam, "phi0": p.phi0,
            "psi": p.psi, "kappa_w": p.kappa_w, "kappa_c": p.kappa_c, "loss": loss}


def run(out_dir="out", n_trials=40, conditions=CONDITIONS, name="bias_trials.csv"):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / name
    todo = [(c, t) for c in conditions for t in range(n_trials)]
    rows = []
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) - 1)) as pool:
        for fu in as_completed([pool.submit(_task, a) for a in todo]):
            rows.append(fu.result())
    rows.sort(key=lambda r: (conditions.index(r["condition"]), r["trial"]))
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    summarize(rows, conditions)
    return rows


def summarize(rows, conditions=CONDITIONS):
    q = lambda a, p: float(np.quantile(a, p))
    print(f"true: lam={TRUE.lam} phi0={TRUE.phi0} psi={TRUE.psi} "
          f"kappa_w={TRUE.kappa_w} kappa_c={TRUE.kappa_c}")
    print(f"{'condition':12s} {'lam med [IQR]':22s} {'geo-mean':8s} "
          f"{'phi0':5s} {'psi':5s} {'k_w':5s} {'k_c':5s}  (medians)")
    for c in conditions:
        rs = [r for r in rows if r["condition"] == c]
        if not rs:
            continue
        lam = np.array([r["lam"] for r in rs])
        med = lambda k: float(np.median([r[k] for r in rs]))
        print(f"{c:12s} {q(lam,.5):.2f} [{q(lam,.25):.2f}-{q(lam,.75):.2f}]"
              f"{'':6s} {np.exp(np.log(lam).mean()):.2f}     "
              f"{med('phi0'):.2f}  {med('psi'):.2f}  {med('kappa_w'):.2f}  {med('kappa_c'):.2f}")


if __name__ == "__main__":
    import argparse
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out")
    ap.add_argument("--trials", type=int, default=40)
    ap.add_argument("--round", type=int, default=1, choices=(1, 2))
    a = ap.parse_args()
    if a.round == 1:
        run(a.out, a.trials)
    else:
        run(a.out, a.trials, FIXES, "bias_fixes.csv")
