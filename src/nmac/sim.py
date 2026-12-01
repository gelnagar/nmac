"""Lanchester-plus-decay simulator. Spec: ARCHITECTURE.md section 4.

Vectorised over engagements. Pure numpy, no global state: all randomness comes
from the Generator passed in, and the draws do not depend on parameter values,
so two calls with the same seed and different Params use common random numbers
(needed for a smooth fitting surface).

Units: time in days, distance in km, defender initial strength = 1, attacker
initial strength = force_ratio.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

Array = np.ndarray


@dataclass(frozen=True)
class Params:
    """The five fitted parameters."""
    lam: float       # adaptation rate per month; half-life = ln2 / lam
    phi0: float      # shock: defender fraction removed at t=0 at full novelty
    psi: float       # panic: fractional drop in break threshold at full novelty
    kappa_w: float   # novelty eroded by full warning
    kappa_c: float   # novelty eroded by full countermeasures

    def __post_init__(self) -> None:
        if self.lam < 0:
            raise ValueError("lam must be >= 0")
        for name in ("phi0", "psi", "kappa_w", "kappa_c"):
            v = getattr(self, name)
            if not 0.0 <= v <= 1.0:
                raise ValueError(f"{name} must be in [0, 1], got {v}")

    @property
    def half_life_months(self) -> float:
        return float("inf") if self.lam == 0 else float(np.log(2.0) / self.lam)


# Named generating models for the recovery study (ARCHITECTURE.md section 5).
def m_const(p: Params) -> Params:
    return Params(0.0, p.phi0, p.psi, p.kappa_w, p.kappa_c)


def m_null(p: Params) -> Params:
    return Params(0.0, 0.0, 0.0, 0.0, 0.0)


@dataclass(frozen=True)
class Fixed:
    """Fixed by assumption in Stage 1. Each gets a sensitivity run, not a fit.

    a0 < b0 encodes the WWI defender's advantage: with these values the
    attacker needs a force ratio above sqrt(b0/a0) ~ 1.73 to win the attrition
    fight without help from novelty.
    """
    a0: float = 0.05         # attacker effectiveness per day
    b0: float = 0.15         # defender effectiveness per day
    beta0: float = 0.40      # defender breaks at this loss fraction (no novelty)
    beta_a: float = 0.30     # attacker culminates at this loss fraction
    v0: float = 10.0         # km/day advance through a gap with full reserves
    t_close: float = 1.0     # mean days until defender reserves close a gap
    d_break: float = 3.0     # km gained by breaking the forward line
    d_creep: float = 1.5     # km gained, at most, without a break
    d_zone: float = 8.0      # km: depth of the defended zone
    sigma_ab: float = 0.25   # lognormal sd on a and b per engagement
    sigma_depth: float = 0.15  # lognormal sd of depth measurement
    t_max: float = 10.0      # days
    n_steps: int = 400


@dataclass(frozen=True)
class Inputs:
    """One entry per engagement. Ordinals are already rescaled to [0, 1]
    (links.py does that; the simulator knows nothing about coding scales)."""
    novel: Array               # 1.0 novel method, 0.0 control
    tau_months: Array          # months since first use by anyone
    warning: Array             # [0, 1]
    counter: Array             # [0, 1]
    force_ratio: Array         # attacker / defender, > 0
    reserves: Array            # [0, 1]
    objective_depth_km: Array  # > 0

    def __post_init__(self) -> None:
        n = len(self.novel)
        for name in self.__dataclass_fields__:
            a = getattr(self, name)
            if a.shape != (n,):
                raise ValueError(f"{name} has shape {a.shape}, expected ({n},)")
        for name in ("novel", "warning", "counter", "reserves"):
            a = getattr(self, name)
            if np.any((a < 0) | (a > 1)):
                raise ValueError(f"{name} must be in [0, 1]")
        if np.any(self.force_ratio <= 0) or np.any(self.objective_depth_km <= 0):
            raise ValueError("force_ratio and objective_depth_km must be > 0")
        if np.any(self.tau_months < 0):
            raise ValueError("tau_months must be >= 0")

    @property
    def n(self) -> int:
        return len(self.novel)


@dataclass(frozen=True)
class Outputs:
    depth_km: Array
    broke: Array            # bool
    exploited: Array        # bool
    casualty_ratio: Array   # attacker losses / defender losses
    nu: Array               # remaining novelty, for diagnostics


def novelty(p: Params, x: Inputs) -> Array:
    """Series-level decay, section 4.1."""
    return (x.novel
            * np.exp(-p.lam * x.tau_months)
            * (1.0 - p.kappa_w * x.warning)
            * (1.0 - p.kappa_c * x.counter))


def simulate(p: Params, x: Inputs, rng: np.random.Generator,
             fixed: Fixed = Fixed(), obs_noise: bool = True) -> Outputs:
    n = x.n
    # Draw everything up front, in a fixed order, independent of p (CRN).
    z_a = rng.standard_normal(n)
    z_b = rng.standard_normal(n)
    e_close = rng.standard_exponential(n)
    z_depth = rng.standard_normal(n)

    nu = novelty(p, x)
    a = fixed.a0 * np.exp(fixed.sigma_ab * z_a)
    b = fixed.b0 * np.exp(fixed.sigma_ab * z_b)

    a_init = x.force_ratio.astype(float)
    A = a_init.copy()
    D = 1.0 - p.phi0 * nu                       # shock
    beta_d = fixed.beta0 * (1.0 - p.psi * nu)   # panic

    broke = (1.0 - D) >= beta_d                 # shock alone can break the line
    done = broke.copy()
    dt = fixed.t_max / fixed.n_steps
    for _ in range(fixed.n_steps):
        if done.all():
            break
        live = ~done
        # Midpoint (RK2) step of the square law.
        a_mid = A - 0.5 * dt * b * D
        d_mid = D - 0.5 * dt * a * A
        A = np.where(live, np.maximum(A - dt * b * d_mid, 0.0), A)
        D = np.where(live, np.maximum(D - dt * a * a_mid, 0.0), D)
        newly_broke = live & ((1.0 - D) >= beta_d)
        # Break is checked first: a simultaneous break and culmination counts
        # as a break.
        culminated = live & ~newly_broke & ((a_init - A) / a_init >= fixed.beta_a)
        broke |= newly_broke
        done |= newly_broke | culminated

    d_loss = 1.0 - D
    a_loss = a_init - A

    gap_days = fixed.t_close * e_close
    depth_break = np.minimum(x.objective_depth_km,
                             fixed.d_break + fixed.v0 * x.reserves * gap_days)
    # beta_d <= 0 only when panic is total; such a row breaks at once, so depth_hold is unused there.
    depth_hold = fixed.d_creep * np.minimum(d_loss / np.maximum(beta_d, 1e-9), 1.0)
    depth = np.where(broke, depth_break, depth_hold)
    exploited = broke & (depth >= fixed.d_zone)   # judged on true depth
    if obs_noise:
        depth = depth * np.exp(fixed.sigma_depth * z_depth)

    ratio = a_loss / np.maximum(d_loss, 1e-6)
    return Outputs(depth_km=depth, broke=broke, exploited=exploited,
                   casualty_ratio=ratio, nu=nu)


def simulate_replicates(p: Params, x: Inputs, seed: int, n_rep: int,
                        fixed: Fixed = Fixed(), obs_noise: bool = True) -> Outputs:
    """n_rep independent runs; arrays come back with shape (n_rep, n).
    Same seed -> same random draws for any Params."""
    seqs = np.random.SeedSequence(seed).spawn(n_rep)
    runs = [simulate(p, x, np.random.default_rng(s), fixed, obs_noise) for s in seqs]
    stack = lambda f: np.stack([getattr(r, f) for r in runs])
    return Outputs(depth_km=stack("depth_km"), broke=stack("broke"),
                   exploited=stack("exploited"),
                   casualty_ratio=stack("casualty_ratio"), nu=stack("nu"))
