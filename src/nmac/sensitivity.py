"""Sensitivity of the reported window to the fixed assumptions (HANDOFF T9).

Data are generated with the default `sim.Fixed`. Each fixed value is then
halved and doubled *in the fitting model only*, as if our assumption were
wrong, and we record how the fitted window, lambda and CV loss move. A
fixed value whose error moves the window a lot needs a better source.

    python -m nmac.cli sensitivity
"""
from __future__ import annotations

import csv
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import fields, replace
from pathlib import Path

import numpy as np

from .evaluate import grouped_cv
from .models import SimModel
from .recovery import synthesize
from .sim import Fixed
from .window import Reference, effective_window

PERTURBED = [f.name for f in fields(Fixed) if f.name not in ("n_steps", "t_max")]
KAPPA_C = 0.5


def _task(args):
    name, factor, n_cases, seed = args
    data = synthesize(n_cases, "decay", np.random.default_rng(seed), 0.15)
    fx = Fixed(n_steps=100)
    if name != "baseline":
        fx = replace(fx, **{name: getattr(fx, name) * factor})
    make = lambda: SimModel("decay", fixed=fx, seed=seed, kappa_c_fixed=KAPPA_C)
    m = make().fit(data.rows_coded, data.obs)
    cv = grouped_cv(make, data.rows_coded, data.obs, data.groups)
    w = effective_window(m.params_, Reference(), fixed=fx)
    return {"assumption": name, "factor": factor, "lam": m.params_.lam,
            "window_months": w.months, "window_censored": w.censored, "cv_loss": cv.loss}


def run(out_dir="out", n_cases: int = 200, seed: int = 0, log=print) -> list[dict]:
    tasks = [("baseline", 1.0, n_cases, seed)] + \
            [(n, f, n_cases, seed) for n in PERTURBED for f in (0.5, 2.0)]
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) - 1)) as ex:
        rows = list(ex.map(_task, tasks))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "sensitivity.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    base = rows[0]
    true_w = effective_window(__import__("nmac.recovery", fromlist=["TRUE"]).TRUE,
                              Reference(), fixed=Fixed(n_steps=100)).months
    lines = ["# Sensitivity of the window to fixed assumptions", "",
             f"One synthetic dataset ({n_cases} cases), generated with the default "
             "assumptions. Each assumption is halved and doubled in the fitting model "
             f"only. True window {true_w:.2f} months; fitted with correct assumptions "
             f"{base['window_months']:.2f}. CV loss with correct assumptions "
             f"{base['cv_loss']:.3f}.", "",
             "| Assumption | Default | Window if halved | Window if doubled | "
             "CV loss if halved | CV loss if doubled |",
             "| --- | --- | --- | --- | --- | --- |"]
    ranked = sorted(PERTURBED, key=lambda n: -max(
        abs(r["window_months"] - base["window_months"]) for r in rows
        if r["assumption"] == n and not np.isnan(r["window_months"])))
    for n in ranked:
        h = next(r for r in rows if r["assumption"] == n and r["factor"] == 0.5)
        d = next(r for r in rows if r["assumption"] == n and r["factor"] == 2.0)
        fmt = lambda r: ("none" if np.isnan(r["window_months"]) else
                         f"{r['window_months']:.2f}{'+' if r['window_censored'] else ''}")
        lines.append(f"| {n} | {getattr(Fixed(), n):g} | {fmt(h)} | {fmt(d)} | "
                     f"{h['cv_loss']:.3f} | {d['cv_loss']:.3f} |")
    lines += ["", "Rows are sorted by how far the window moves. A CV loss well above "
              "the correct-assumption loss means the data would reveal that error; "
              "a moved window with unchanged CV loss is the dangerous case, because "
              "the data cannot catch it."]
    (out / "sensitivity.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    log(f"wrote {out / 'sensitivity.md'}")
    return rows
