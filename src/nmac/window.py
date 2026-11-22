"""Effective window: the reported measure of how long a novel method keeps
working. ARCHITECTURE.md section 4.4.

Why not report lambda or its half-life: at first use the effect is saturated
(the line breaks whatever the exact effect size), so the data cannot separate
"large effect, fast decay" from "moderate effect, slower decay". Fits spread
along that ridge and lambda comes out 20-70% high. What the data do pin down
is *when the method stops working*, which is the same everywhere on the ridge.
On synthetic data the window is recovered within about 6% where the half-life
is 35% off (out/bias_trials.csv).

Definition: for a reference engagement, the excess break probability is
P(break | novel method, tau months after first use) - P(break | no novel
method). The effective window is the tau at which that excess has fallen to
`frac` (default half) of its value at tau = 0.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .sim import Fixed, Inputs, Params, simulate


@dataclass(frozen=True)
class Reference:
    """The engagement the window is quoted for. State it wherever a window is
    reported: a window is a property of the method *and* the setting."""
    force_ratio: float = 1.5
    warning: float = 0.0          # [0, 1]
    counter: float = 0.0          # [0, 1]; 0 = decay from time alone
    reserves: float = 1 / 3
    objective_depth_km: float = 8.0


@dataclass(frozen=True)
class Window:
    months: float                 # nan if the method has no effect at tau = 0
    censored: bool                # True if the excess never fell to frac by t_max
    excess_at_zero: float
    taus: np.ndarray
    excess: np.ndarray


def effective_window(p: Params, ref: Reference = Reference(), frac: float = 0.5,
                     t_max: float = 24.0, n_grid: int = 121, n_rep: int = 600,
                     seed: int = 5, fixed: Fixed = Fixed(n_steps=100),
                     min_effect: float = 0.02) -> Window:
    taus = np.linspace(0.0, t_max, n_grid)
    m = n_grid * n_rep

    def p_break(novel: float) -> np.ndarray:
        x = Inputs(novel=np.full(m, novel), tau_months=np.tile(taus, n_rep),
                   warning=np.full(m, ref.warning), counter=np.full(m, ref.counter),
                   force_ratio=np.full(m, ref.force_ratio),
                   reserves=np.full(m, ref.reserves),
                   objective_depth_km=np.full(m, ref.objective_depth_km))
        # Same seed for both arms: common random numbers cancel most noise.
        out = simulate(p, x, np.random.default_rng(seed), fixed)
        return out.broke.reshape(n_rep, n_grid).mean(0)

    excess = p_break(1.0) - p_break(0.0)
    e0 = float(excess[0])
    if e0 < min_effect:
        return Window(float("nan"), False, e0, taus, excess)
    target = frac * e0
    below = np.flatnonzero(excess <= target)
    if len(below) == 0:
        return Window(float(t_max), True, e0, taus, excess)
    i = int(below[0])
    if i == 0:
        return Window(0.0, False, e0, taus, excess)
    y0, y1 = excess[i - 1], excess[i]
    months = taus[i - 1] + (y0 - target) / max(y0 - y1, 1e-9) * (taus[i] - taus[i - 1])
    return Window(float(months), False, e0, taus, excess)


# --------------------------------------------------------------------------
# Interval by campaign bootstrap (HANDOFF T10)
# --------------------------------------------------------------------------

def _boot_task(args):
    rows, obs_arrays, ref, model_kw, seed = args
    from .models import Obs, SimModel
    obs = Obs(*obs_arrays)
    m = SimModel("decay", seed=seed, **model_kw).fit(rows, obs)
    return effective_window(m.params_, ref).months


def bootstrap_window(rows: list[dict], obs, groups, ref: Reference = Reference(),
                     n_boot: int = 200, model_kw: dict | None = None, seed: int = 0,
                     workers: int | None = None, qs=(0.1, 0.9)) -> dict:
    """Resample campaigns with replacement, refit, recompute the window.
    Campaigns, not rows, are resampled because rows within a campaign are
    correlated (D4). Returns the requested quantiles and the share of
    resamples where the window was undefined or ran past the horizon."""
    import os
    from concurrent.futures import ProcessPoolExecutor

    groups = np.asarray(groups)
    camps = np.unique(groups)
    by_camp = {c: np.flatnonzero(groups == c) for c in camps}
    rng = np.random.default_rng(seed)
    tasks = []
    for b in range(n_boot):
        pick = rng.choice(camps, size=len(camps), replace=True)
        idx = np.concatenate([by_camp[c] for c in pick])
        sub = (obs.depth_km[idx], obs.broke[idx], obs.exploited[idx],
               None if obs.casualty_ratio is None else obs.casualty_ratio[idx])
        tasks.append(([rows[i] for i in idx], sub, ref, model_kw or {}, seed + 1 + b))
    workers = workers or max(1, (os.cpu_count() or 2) - 1)
    if workers == 1:
        months = [_boot_task(t) for t in tasks]
    else:
        with ProcessPoolExecutor(workers) as ex:
            months = list(ex.map(_boot_task, tasks))
    m = np.array(months, float)
    ok = ~np.isnan(m)
    return {
        "n_boot": n_boot,
        "quantiles": {q: float(np.quantile(m[ok], q)) for q in qs} if ok.any() else {},
        "share_no_effect": float((~ok).mean()),
        "share_at_horizon": float((m[ok] >= 24.0).mean()) if ok.any() else 0.0,
    }
