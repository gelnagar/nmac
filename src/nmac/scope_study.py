"""Scope study: does fixing kappa_c, or splitting attacks into sector rows,
make decay recoverable at Stage 1 size? Follows the T1 recovery sweep.

Conditions (all at coding noise p_flip = 0.15, true kappa_c = 0.5):
  free          kappa_c fitted                 (re-run of T1, same data)
  fixed_true    kappa_c fixed at 0.5           (best case for the assumption)
  fixed_half    kappa_c fixed at 0.25          (assumption too weak)
  fixed_double  kappa_c fixed at 1.0           (assumption too strong)
  sectors3      3 sector rows per attack, kappa_c fitted
  sectors3_fix  3 sector rows per attack, kappa_c fixed at 0.5

Sector conditions run at N = 300 and 600 rows, which is about the same number
of attacks and campaigns as N = 100 and 200 without splitting.

    python -m nmac.scope_study --out out
"""
from __future__ import annotations

import csv
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

from .models import VARIANTS
from .recovery import TRUE, _wilson, run_trial, trial_seed

P_FLIP = 0.15
CONDITIONS = {
    #  name           kappa_c_fixed  sectors  Ns
    "free":         (None,          1, (100, 200)),
    "fixed_true":   (TRUE.kappa_c,  1, (100, 200)),
    "fixed_half":   (TRUE.kappa_c / 2, 1, (100, 200)),
    "fixed_double": (1.0,           1, (100, 200)),
    "sectors3":     (None,          3, (300, 600)),
    "sectors3_fix": (TRUE.kappa_c,  3, (300, 600)),
}
GENERATORS = ("decay", "const")
FIELDS = ["condition", "n_cases", "generator", "trial", "seed", "kappa_c_fixed",
          "sectors", "selected_1se", "selected_min", "loss_null", "loss_const",
          "loss_decay", "lam_hat", "lam_true", "seconds"]


def _task(args):
    cond, n, g, t = args
    kc, sectors, _ = CONDITIONS[cond]
    # Same seed as T1 for the same (n, generator, trial): paired comparisons.
    seed = trial_seed(n, g, P_FLIP, t)
    t0 = time.perf_counter()
    tr = run_trial(n, g, seed, P_FLIP, sectors=sectors, kappa_c_fixed=kc)
    return {"condition": cond, "n_cases": n, "generator": g, "trial": t,
            "seed": seed, "kappa_c_fixed": "" if kc is None else kc,
            "sectors": sectors, "selected_1se": tr.selected,
            "selected_min": min(tr.cv_loss, key=tr.cv_loss.get),
            "loss_null": tr.cv_loss["null"], "loss_const": tr.cv_loss["const"],
            "loss_decay": tr.cv_loss["decay"], "lam_hat": tr.lam_hat,
            "lam_true": tr.lam_true, "seconds": round(time.perf_counter() - t0, 2)}


def _read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["n_cases"], r["trial"] = int(r["n_cases"]), int(r["trial"])
        for k in ("lam_hat", "lam_true", "seconds"):
            r[k] = float(r[k])
    return rows


def run(out_dir="out", n_trials=30, conditions=tuple(CONDITIONS), log=print):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "scope_trials.csv"
    have = {(r["condition"], r["n_cases"], r["generator"], r["trial"]) for r in _read(path)}
    todo = [(c, n, g, t) for c in conditions for n in CONDITIONS[c][2]
            for g in GENERATORS for t in range(n_trials)
            if (c, n, g, t) not in have]
    todo.sort(key=lambda a: -a[1])
    log(f"{len(have)} trials on disk, {len(todo)} to run")
    if todo:
        new = not path.exists()
        with path.open("a", newline="", encoding="utf-8") as f, \
             ProcessPoolExecutor(max(1, (os.cpu_count() or 2) - 1)) as pool:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            if new:
                w.writeheader()
            futs = [pool.submit(_task, a) for a in todo]
            for i, fu in enumerate(as_completed(futs), 1):
                w.writerow(fu.result())
                f.flush()
                if i % 25 == 0 or i == len(todo):
                    log(f"  {i}/{len(todo)} trials done")
    report(_read(path), out)


def report(rows: list[dict], out: Path) -> None:
    lines = ["# Scope study", "",
             "P(correct model), one-SE rule, with the lowest-loss rule in brackets "
             "and a 95% Wilson interval. Lambda is the full-data decay-model "
             "estimate when the true model is decay (true 0.5). Coding noise "
             "p_flip = 0.15; 30 trials per cell.", "",
             "| Condition | N rows | decay found | const found | lambda median [IQR] |",
             "| --- | --- | --- | --- | --- |"]
    for cond in CONDITIONS:
        for n in CONDITIONS[cond][2]:
            cell = {g: [r for r in rows if r["condition"] == cond and
                        r["n_cases"] == n and r["generator"] == g] for g in GENERATORS}
            if not all(cell.values()):
                continue

            def fmt(g):
                rs = cell[g]
                k1 = sum(r["selected_1se"] == g for r in rs)
                km = sum(r["selected_min"] == g for r in rs)
                lo, hi = _wilson(k1, len(rs))
                return f"{k1/len(rs):.2f} [{km/len(rs):.2f}] ({lo:.2f}-{hi:.2f})"

            lam = np.array([r["lam_hat"] for r in cell["decay"]])
            lines.append(f"| {cond} | {n} | {fmt('decay')} | {fmt('const')} | "
                         f"{np.median(lam):.2f} [{np.quantile(lam, .25):.2f}-"
                         f"{np.quantile(lam, .75):.2f}] |")
    (out / "scope.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    plot(rows, out)


LABELS = {
    "free": "Baseline (fitted)",
    "fixed_true": "Fixed, correct value",
    "fixed_half": "Fixed, half (wrong)",
    "fixed_double": "Fixed, double (wrong)",
    "sectors3": "3 sectors, fitted",
    "sectors3_fix": "3 sectors + fixed",
}


def plot(rows: list[dict], out: Path) -> None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    # One row per (condition, N); small N on top within each condition.
    keys = [(c, n) for c in CONDITIONS for n in CONDITIONS[c][2]
            if all(any(r["condition"] == c and r["n_cases"] == n and r["generator"] == g
                       for r in rows) for g in GENERATORS)]
    if not keys:
        return
    ys = np.arange(len(keys))[::-1].astype(float)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 0.42 * len(keys) + 1.8),
                                   sharey=True, gridspec_kw={"width_ratios": [1.4, 1]})
    colors = {"decay": "#2a7f62", "const": "#c0602a"}
    names = {"decay": "Found decay (true model: decay)",
             "const": "Found constant (true model: constant)"}
    for gi, g in enumerate(GENERATORS):
        off = 0.13 if gi == 0 else -0.13
        for y, (c, n) in zip(ys, keys):
            rs = [r for r in rows if r["condition"] == c and r["n_cases"] == n
                  and r["generator"] == g]
            k = sum(r["selected_1se"] == g for r in rs)
            p = k / len(rs)
            lo, hi = _wilson(k, len(rs))
            ax1.errorbar(p, y + off, xerr=[[p - lo], [hi - p]], fmt="o",
                         color=colors[g], capsize=3, ms=6,
                         label=names[g] if y == ys[0] else None)
    ax1.axvline(0.8, ls="--", lw=1, color="grey")
    ax1.text(0.8, ys[0] + 0.75, " 80% gate", color="grey", fontsize=9, va="bottom")
    ax1.set_xlim(0, 1.02)
    ax1.set_xlabel("Share of trials with the right model chosen\n(95% interval)")
    ax1.set_title("Can it tell decay from a constant effect?", loc="left", fontsize=11)
    fig.legend(*ax1.get_legend_handles_labels(), loc="lower center", ncol=2,
               fontsize=9, frameon=False, bbox_to_anchor=(0.5, 0.0))

    for y, (c, n) in zip(ys, keys):
        lam = np.array([r["lam_hat"] for r in rows if r["condition"] == c and
                        r["n_cases"] == n and r["generator"] == "decay"])
        med, q1, q3 = np.median(lam), np.quantile(lam, .25), np.quantile(lam, .75)
        ax2.errorbar(med, y, xerr=[[med - q1], [q3 - med]], fmt="s",
                     color="#3b5ba5", capsize=3, ms=6)
    ax2.axvline(TRUE.lam, color="black", lw=1)
    ax2.text(TRUE.lam, ys[0] + 0.75, " true 0.5", fontsize=9, va="bottom")
    ax2.set_xlabel("Decay rate per month\n(median and middle 50% of trials)")
    ax2.set_title("Is the decay rate right?", loc="left", fontsize=11)
    ax2.set_xlim(0, max(2.0, ax2.get_xlim()[1]))

    ax1.set_yticks(ys, [f"{LABELS[c]}, N={n}" for c, n in keys])
    for i, y in enumerate(ys):
        if i and keys[i][0] != keys[i - 1][0]:
            for ax in (ax1, ax2):
                ax.axhline(y + 0.5, color="#dddddd", lw=0.8)
    ax1.set_ylim(ys[-1] - 0.7, ys[0] + 1.3)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(out / "scope.png", dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    import argparse
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out")
    ap.add_argument("--trials", type=int, default=30)
    ap.add_argument("--conditions", nargs="+", default=list(CONDITIONS))
    a = ap.parse_args()
    run(a.out, a.trials, tuple(a.conditions))
