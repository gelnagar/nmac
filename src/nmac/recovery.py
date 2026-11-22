"""Simulation recovery study. ARCHITECTURE.md section 5.

Question: with N cases coded as noisily as we expect, can the pipeline tell
which model generated the data, and recover lambda? The deliverable is a
power curve over N and noise, produced before any historical case is coded.

Here: the synthetic-data generator and one cell of the study. The sweep over
cells, parallelism, output tables and plots are in HANDOFF.md.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .evaluate import grouped_cv, select_one_se
from .links import inputs_from_features
from .models import VARIANTS, Obs, SimModel, Variant
from .sim import Fixed, Params, m_const, m_null, simulate

TRUE = Params(lam=0.5, phi0=0.3, psi=0.6, kappa_w=0.3, kappa_c=0.5)


def true_params(generator: Variant, base: Params = TRUE) -> Params:
    return {"decay": base, "const": m_const(base), "null": m_null(base)}[generator]


@dataclass(frozen=True)
class Synthetic:
    rows_true: list[dict]       # features as they really were
    rows_coded: list[dict]      # features after coding noise: what the fitter sees
    obs: Obs
    groups: np.ndarray          # campaign ids


def _ordinal(rng, p_high: float) -> int:
    """0-3 with mean rising in p_high."""
    return int(rng.binomial(3, np.clip(p_high, 0.02, 0.98)))


def synthesize(n_cases: int, generator: Variant, rng: np.random.Generator,
               p_flip: float = 0.15, fixed: Fixed = Fixed(n_steps=100),
               base: Params = TRUE) -> Synthetic:
    """Campaigns of 1-6 attacks; about half the campaigns use a novel method.

    Countermeasures and defender experience rise with time since first use,
    as they would in reality. That collinearity is what makes lambda hard to
    separate from kappa_c, so it must be in the test data.
    """
    rows, groups = [], []
    camp = 0
    while len(rows) < n_cases:
        size = int(rng.integers(1, 7))
        novel = rng.random() < 0.5
        tau = 0.0 if rng.random() < 0.4 else float(rng.exponential(6.0))
        ratio_c = float(np.exp(rng.normal(np.log(1.5), 0.25)))
        for pos in range(1, size + 1):
            if len(rows) >= n_cases:
                break
            adapted = 1.0 - np.exp(-0.4 * tau)      # generator's own, not `lam`
            rows.append(dict(
                method="chemical" if novel else "none",
                months_since_first_use=round(tau, 2) if novel else 0.0,
                warning=_ordinal(rng, 0.25 + 0.4 * adapted) if novel else 0,
                countermeasures=_ordinal(rng, 0.1 + 0.8 * adapted) if novel else 0,
                defender_experience=_ordinal(rng, adapted) if novel else 0,
                force_ratio=float(ratio_c * np.exp(rng.normal(0, 0.2))),
                front_width_km=float(np.exp(rng.normal(np.log(8.0), 0.5))),
                terrain="open",
                reserves_in_reach=_ordinal(rng, 0.4),
                objective_depth_km=float(np.exp(rng.normal(np.log(8.0), 0.6))),
                series_position=pos,
            ))
            groups.append(camp)
            tau += float(rng.uniform(0.1, 1.5))
        camp += 1

    out = simulate(true_params(generator, base), inputs_from_features(rows), rng, fixed)
    obs = Obs(out.depth_km, out.broke, out.exploited, out.casualty_ratio)

    coded = []
    for r in rows:
        c = dict(r)
        if r["method"] != "none":
            for k in ("warning", "countermeasures", "defender_experience",
                      "reserves_in_reach"):
                if rng.random() < p_flip:
                    c[k] = int(np.clip(c[k] + rng.choice([-1, 1]), 0, 3))
        else:
            if rng.random() < p_flip:
                c["reserves_in_reach"] = int(np.clip(
                    c["reserves_in_reach"] + rng.choice([-1, 1]), 0, 3))
        # Strength estimates are noisy for every case.
        c["force_ratio"] = float(c["force_ratio"] * np.exp(rng.normal(0, 0.1)))
        coded.append(c)
    return Synthetic(rows, coded, obs, np.array(groups))


def synthesize_sectors(n_cases: int, generator: Variant, rng: np.random.Generator,
                       sectors: int, p_flip: float = 0.15,
                       fixed: Fixed = Fixed(n_steps=100), base: Params = TRUE
                       ) -> Synthetic:
    """Like `synthesize`, but each attack is split into `sectors` rows (the
    sector-by-week idea). Sector rows of one attack share everything the
    attack shares in reality: method, timing, warning, countermeasures,
    experience, reserves, and their coding (coded once, so a coding error
    hits every sector). Only local strength, width and objective vary. This
    is deliberately pessimistic: split rows add outcome replicates, not new
    information about the pre-attack situation.
    """
    attacks, groups = [], []   # attacks: (true_shared, coded_shared, position)
    rows_true, rows_coded = [], []
    camp = 0
    while len(rows_true) < n_cases:
        size = int(rng.integers(1, 7))
        novel = rng.random() < 0.5
        tau = 0.0 if rng.random() < 0.4 else float(rng.exponential(6.0))
        ratio_c = float(np.exp(rng.normal(np.log(1.5), 0.25)))
        for pos in range(1, size + 1):
            if len(rows_true) >= n_cases:
                break
            adapted = 1.0 - np.exp(-0.4 * tau)
            shared = dict(
                method="chemical" if novel else "none",
                months_since_first_use=round(tau, 2) if novel else 0.0,
                warning=_ordinal(rng, 0.25 + 0.4 * adapted) if novel else 0,
                countermeasures=_ordinal(rng, 0.1 + 0.8 * adapted) if novel else 0,
                defender_experience=_ordinal(rng, adapted) if novel else 0,
                terrain="open",
                reserves_in_reach=_ordinal(rng, 0.4),
                series_position=pos,
            )
            coded = dict(shared)
            keys = (("warning", "countermeasures", "defender_experience",
                     "reserves_in_reach") if novel else ("reserves_in_reach",))
            for k in keys:
                if rng.random() < p_flip:
                    coded[k] = int(np.clip(coded[k] + rng.choice([-1, 1]), 0, 3))
            attack_ratio = float(ratio_c * np.exp(rng.normal(0, 0.2)))
            for _ in range(sectors):
                if len(rows_true) >= n_cases:
                    break
                local = dict(
                    force_ratio=float(attack_ratio * np.exp(rng.normal(0, 0.15))),
                    front_width_km=float(np.exp(rng.normal(np.log(8.0 / sectors), 0.3))),
                    objective_depth_km=float(np.exp(rng.normal(np.log(8.0), 0.4))),
                )
                rows_true.append({**shared, **local})
                rows_coded.append({**coded, **local, "force_ratio": float(
                    local["force_ratio"] * np.exp(rng.normal(0, 0.1)))})
                groups.append(camp)
            tau += float(rng.uniform(0.1, 1.5))
        camp += 1

    out = simulate(true_params(generator, base), inputs_from_features(rows_true), rng, fixed)
    return Synthetic(rows_true, rows_coded,
                     Obs(out.depth_km, out.broke, out.exploited, out.casualty_ratio),
                     np.array(groups))


@dataclass(frozen=True)
class Trial:
    generator: Variant
    selected: Variant
    cv_loss: dict[str, float]
    lam_hat: float | None       # from a full-data fit of the decay variant
    lam_true: float

    @property
    def correct(self) -> bool:
        return self.selected == self.generator


def run_trial(n_cases: int, generator: Variant, seed: int, p_flip: float = 0.15,
              n_splits: int = 5, sectors: int = 1, **sim_model_kw) -> Trial:
    """sectors=1 reproduces the T1 data exactly for the same seed, so results
    under other model settings (e.g. kappa_c_fixed) are paired with T1."""
    rng = np.random.default_rng(seed)
    data = (synthesize(n_cases, generator, rng, p_flip) if sectors == 1 else
            synthesize_sectors(n_cases, generator, rng, sectors, p_flip))
    results = {
        v: grouped_cv(lambda v=v: SimModel(v, seed=seed, **sim_model_kw),
                      data.rows_coded, data.obs, data.groups, n_splits)
        for v in VARIANTS
    }
    selected = select_one_se(results, VARIANTS)
    full = SimModel("decay", seed=seed, **sim_model_kw).fit(data.rows_coded, data.obs)
    return Trial(generator, selected, {k: r.loss for k, r in results.items()},
                 full.params_.lam, true_params(generator).lam)


# --------------------------------------------------------------------------
# Sweep (HANDOFF T1). Parallel over trials, resumable at trial level: every
# finished trial is appended to out/recovery_trials.csv, and a re-run skips
# trials already there. Cell summaries are recomputed from that file.
# --------------------------------------------------------------------------

TRIAL_FIELDS = ["n_cases", "generator", "p_flip", "trial", "seed", "selected_1se",
                "selected_min", "loss_null", "loss_const", "loss_decay",
                "lam_hat", "lam_true", "seconds"]


def trial_seed(n_cases: int, generator: str, p_flip: float, trial: int) -> int:
    """Deterministic and distinct per (cell, trial), stable across runs."""
    import hashlib
    key = f"{n_cases}|{generator}|{p_flip:.4f}|{trial}".encode()
    return int.from_bytes(hashlib.sha256(key).digest()[:4], "little")


def _trial_task(args: tuple) -> dict:
    import time
    n_cases, generator, p_flip, trial = args
    seed = trial_seed(n_cases, generator, p_flip, trial)
    t0 = time.perf_counter()
    tr = run_trial(n_cases, generator, seed, p_flip)
    return {
        "n_cases": n_cases, "generator": generator, "p_flip": p_flip,
        "trial": trial, "seed": seed, "selected_1se": tr.selected,
        "selected_min": min(tr.cv_loss, key=tr.cv_loss.get),
        "loss_null": tr.cv_loss["null"], "loss_const": tr.cv_loss["const"],
        "loss_decay": tr.cv_loss["decay"], "lam_hat": tr.lam_hat,
        "lam_true": tr.lam_true, "seconds": round(time.perf_counter() - t0, 2),
    }


def _read_trials(path) -> list[dict]:
    import csv
    from pathlib import Path
    path = Path(path)
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["n_cases"], r["trial"] = int(r["n_cases"]), int(r["trial"])
        for k in ("p_flip", "loss_null", "loss_const", "loss_decay", "lam_hat",
                  "lam_true", "seconds"):
            r[k] = float(r[k])
    return rows


def sweep(ns=(30, 60, 100, 200, 400), generators=VARIANTS,
          p_flips=(0.0, 0.15, 0.30), n_trials: int = 30,
          out_dir="out", max_workers: int | None = None, log=print) -> list[dict]:
    """Run every missing trial, then write the cell table and report."""
    import csv
    import os
    from concurrent.futures import ProcessPoolExecutor, as_completed
    from pathlib import Path

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    trials_path = out / "recovery_trials.csv"
    have = {(r["n_cases"], r["generator"], round(r["p_flip"], 4), r["trial"])
            for r in _read_trials(trials_path)}
    todo = [(n, g, p, t) for n in ns for g in generators for p in p_flips
            for t in range(n_trials) if (n, g, round(p, 4), t) not in have]
    # Largest first so the slow trials do not straggle at the end.
    todo.sort(key=lambda a: -a[0])
    log(f"{len(have)} trials on disk, {len(todo)} to run")

    if todo:
        new_file = not trials_path.exists()
        workers = max_workers or max(1, (os.cpu_count() or 2) - 1)
        with trials_path.open("a", newline="", encoding="utf-8") as f, \
             ProcessPoolExecutor(max_workers=workers) as pool:
            w = csv.DictWriter(f, fieldnames=TRIAL_FIELDS)
            if new_file:
                w.writeheader()
            futures = [pool.submit(_trial_task, a) for a in todo]
            for i, fut in enumerate(as_completed(futures), 1):
                w.writerow(fut.result())
                f.flush()
                if i % 25 == 0 or i == len(todo):
                    log(f"  {i}/{len(todo)} trials done")

    cells = summarize(_read_trials(trials_path))
    write_report(cells, out)
    return cells


def summarize(trials: list[dict]) -> list[dict]:
    groups: dict[tuple, list[dict]] = {}
    for r in trials:
        groups.setdefault((r["n_cases"], r["generator"], round(r["p_flip"], 4)), []).append(r)
    cells = []
    for (n, g, p), rs in sorted(groups.items(), key=lambda kv: (kv[0][1], kv[0][2], kv[0][0])):
        lam = np.array([r["lam_hat"] for r in rs])
        k = len(rs)
        c1 = sum(r["selected_1se"] == g for r in rs)
        cm = sum(r["selected_min"] == g for r in rs)
        cells.append({
            "n_cases": n, "generator": g, "p_flip": p, "n_trials": k,
            "p_correct_1se": c1 / k, "p_correct_min": cm / k,
            # Wilson 95% interval: with 30 trials a cell is still noisy.
            "ci_1se": _wilson(c1, k),
            "picked_1se": {v: sum(r["selected_1se"] == v for r in rs) for v in VARIANTS},
            "lam_true": rs[0]["lam_true"],
            "lam_median": float(np.median(lam)),
            "lam_q25": float(np.quantile(lam, 0.25)),
            "lam_q75": float(np.quantile(lam, 0.75)),
            "mean_seconds": float(np.mean([r["seconds"] for r in rs])),
        })
    return cells


def _wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (float(max(0.0, c - h)), float(min(1.0, c + h)))


def write_report(cells: list[dict], out_dir) -> None:
    import csv
    from pathlib import Path
    out = Path(out_dir)
    flat = []
    for c in cells:
        flat.append({**{k: v for k, v in c.items() if k not in ("ci_1se", "picked_1se")},
                     "ci_1se_lo": c["ci_1se"][0], "ci_1se_hi": c["ci_1se"][1],
                     **{f"picked_{v}": n for v, n in c["picked_1se"].items()}})
    if flat:
        with (out / "recovery.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(flat[0]))
            w.writeheader()
            w.writerows(flat)

    lines = ["# Recovery study: power curve", "",
             "P(correct model) by number of cases, one-SE rule (lowest-CV-loss rule "
             "in brackets). 95% Wilson interval for the one-SE rule.", ""]
    for p in sorted({c["p_flip"] for c in cells}):
        lines += [f"## Coding noise p_flip = {p}", "",
                  "| N | null | const | decay | decay picked as | lambda (true 0.5): median [IQR] |",
                  "| --- | --- | --- | --- | --- | --- |"]
        for n in sorted({c["n_cases"] for c in cells}):
            row = {c["generator"]: c for c in cells
                   if c["p_flip"] == p and c["n_cases"] == n}
            fmt = lambda g: (f"{row[g]['p_correct_1se']:.2f} [{row[g]['p_correct_min']:.2f}] "
                             f"({row[g]['ci_1se'][0]:.2f}-{row[g]['ci_1se'][1]:.2f})"
                             if g in row else "-")
            d = row.get("decay")
            picked = (", ".join(f"{v} {k}" for v, k in d["picked_1se"].items() if k)
                      if d else "-")
            lam = (f"{d['lam_median']:.2f} [{d['lam_q25']:.2f}-{d['lam_q75']:.2f}]"
                   if d else "-")
            lines.append(f"| {n} | {fmt('null')} | {fmt('const')} | {fmt('decay')} "
                         f"| {picked} | {lam} |")
        lines.append("")
    (out / "recovery.md").write_text("\n".join(lines), encoding="utf-8")

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    ps = sorted({c["p_flip"] for c in cells})
    fig, axes = plt.subplots(1, len(ps), figsize=(4.2 * len(ps), 3.6), sharey=True,
                             squeeze=False)
    for ax, p in zip(axes[0], ps):
        for g in VARIANTS:
            cs = sorted((c for c in cells if c["p_flip"] == p and c["generator"] == g),
                        key=lambda c: c["n_cases"])
            if not cs:
                continue
            xs = [c["n_cases"] for c in cs]
            ys = [c["p_correct_1se"] for c in cs]
            lo = [y - c["ci_1se"][0] for y, c in zip(ys, cs)]
            hi = [c["ci_1se"][1] - y for y, c in zip(ys, cs)]
            ax.errorbar(xs, ys, yerr=[lo, hi], marker="o", capsize=3, label=g)
        ax.axhline(0.8, ls="--", lw=1, color="grey")
        ax.set_xscale("log")
        ax.set_xticks(sorted({c["n_cases"] for c in cells}))
        ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
        ax.set_title(f"coding noise p_flip = {p}")
        ax.set_xlabel("cases (N)")
    axes[0][0].set_ylabel("P(correct model)")
    axes[0][0].set_ylim(0, 1.02)
    axes[0][-1].legend(title="true model", loc="lower right")
    fig.tight_layout()
    fig.savefig(out / "recovery.png", dpi=130)
    plt.close(fig)


def run_cell(n_cases: int, generator: Variant, n_trials: int, seed: int = 0,
             p_flip: float = 0.15, **kw) -> dict:
    """One point on the power curve."""
    trials = [run_trial(n_cases, generator, seed * 100_003 + t, p_flip, **kw)
              for t in range(n_trials)]
    lam = np.array([t.lam_hat for t in trials])
    picks = [t.selected for t in trials]
    return {
        "n_cases": n_cases, "generator": generator, "p_flip": p_flip,
        "n_trials": n_trials,
        "p_correct": float(np.mean([t.correct for t in trials])),
        "selected_counts": {v: picks.count(v) for v in VARIANTS},
        "lam_true": trials[0].lam_true,
        "lam_hat_median": float(np.median(lam)),
        "lam_hat_iqr": [float(np.quantile(lam, 0.25)), float(np.quantile(lam, 0.75))],
    }


if __name__ == "__main__":
    import argparse
    import os
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    ap = argparse.ArgumentParser(description="Recovery study sweep (HANDOFF T1)")
    ap.add_argument("--ns", type=int, nargs="+", default=[30, 60, 100, 200, 400])
    ap.add_argument("--p-flips", type=float, nargs="+", default=[0.0, 0.15, 0.30])
    ap.add_argument("--trials", type=int, default=30)
    ap.add_argument("--out", default="out")
    ap.add_argument("--workers", type=int, default=None)
    a = ap.parse_args()
    sweep(a.ns, VARIANTS, a.p_flips, a.trials, a.out, a.workers)
