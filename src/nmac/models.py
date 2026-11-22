"""Models behind one interface. ARCHITECTURE.md section 4.3.

Every model: fit(rows, obs) -> self ; predict(rows) -> Pred.
`rows` are the plain feature dicts from schema.case_features.

Here: the simulation-based model in its three variants, and the base-rate
baseline. Logistic, kNN and force-ratio baselines are added in
models_stat.py against the same interface (see HANDOFF.md).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from scipy.stats import qmc

from .links import inputs_from_features
from .sim import Fixed, Inputs, Params, simulate


@dataclass(frozen=True)
class Obs:
    depth_km: np.ndarray
    broke: np.ndarray       # bool or 0/1
    exploited: np.ndarray
    casualty_ratio: np.ndarray | None = None   # attacker / defender; fitting only

    def take(self, idx) -> "Obs":
        cr = None if self.casualty_ratio is None else self.casualty_ratio[idx]
        return Obs(self.depth_km[idx], self.broke[idx], self.exploited[idx], cr)


@dataclass(frozen=True)
class Pred:
    p_broke: np.ndarray
    p_exploited: np.ndarray
    log_depth: np.ndarray   # E[log(1 + depth_km)]


def loss_terms(pred: Pred, obs: Obs) -> np.ndarray:
    """Per-case loss: Brier(broke) + Brier(exploited) + squared log-depth error.
    The single definition used for fitting, CV and model selection."""
    return ((pred.p_broke - obs.broke.astype(float)) ** 2
            + (pred.p_exploited - obs.exploited.astype(float)) ** 2
            + (pred.log_depth - np.log1p(obs.depth_km)) ** 2)


class Model(Protocol):
    def fit(self, rows: list[dict], obs: Obs) -> "Model": ...
    def predict(self, rows: list[dict]) -> Pred: ...


class BaseRate:
    def fit(self, rows, obs):
        self._b = float(np.mean(obs.broke))
        self._e = float(np.mean(obs.exploited))
        self._d = float(np.mean(np.log1p(obs.depth_km)))
        return self

    def predict(self, rows):
        n = len(rows)
        return Pred(np.full(n, self._b), np.full(n, self._e), np.full(n, self._d))


# --------------------------------------------------------------------------

Variant = Literal["decay", "const", "null"]
VARIANTS: tuple[Variant, ...] = ("null", "const", "decay")   # simplest first

_LAM_LO, _LAM_HI = 0.02, 3.0
_EPS = 1e-4


_LAM_CAP = 10.0   # per month: novelty gone within days. Keeps the polish
                  # step from running lam off to infinity when it has no effect.


def _sigmoid(u):
    return expit(u)


def _logit(p):
    return np.log(p / (1.0 - p))


def _tile(x: Inputs, reps: int) -> Inputs:
    return Inputs(**{k: np.tile(getattr(x, k), reps) for k in x.__dataclass_fields__})


class SimModel:
    """Simulation-based fit of the Lanchester-plus-decay model.

    Replicates are run as one long vector (inputs tiled n_rep times) so a loss
    evaluation is a single simulate() call. The seed is fixed for the life of
    the object, so the loss is a deterministic function of the parameters
    (common random numbers). It is still piecewise-flat in places because
    broke/exploited are indicators; hence a space-filling search first and a
    derivative-free polish second.

    kappa_c_fixed: set to 0.0 to fit without coded countermeasures
    (ARCHITECTURE.md 4.1: compare lambda with and without them).
    """

    def __init__(self, variant: Variant = "decay", fixed: Fixed = Fixed(n_steps=100),
                 n_rep: int = 32, n_rep_pred: int = 200, n_search: int = 40,
                 max_iter: int = 80, seed: int = 0,
                 kappa_c_fixed: float | None = None, debias: bool = False,
                 fixed_params: dict[str, float] | None = None,
                 w_casualty: float = 0.0, n_polish: int = 1) -> None:
        # fixed_params: any of phi0, psi, kappa_w, kappa_c held at a value.
        # w_casualty: weight of the casualty-ratio term in the fitting
        #   objective (needs Obs.casualty_ratio). It is what separates the
        #   shock channel (phi0) from the panic channel (psi).
        # n_polish: number of best search points polished by Nelder-Mead.
        self.fixed_params = dict(fixed_params or {})
        if kappa_c_fixed is not None:
            self.fixed_params["kappa_c"] = kappa_c_fixed
        self.w_casualty, self.n_polish = w_casualty, n_polish
        self.debias = debias
        self.variant = variant
        self.fixed = fixed
        self.n_rep, self.n_rep_pred = n_rep, n_rep_pred
        self.n_search, self.max_iter = n_search, max_iter
        self.seed = seed
        self.kappa_c_fixed = kappa_c_fixed
        self.params_: Params | None = None
        self.train_loss_: float | None = None

    # -- parameter vector <-> Params ---------------------------------------

    def _names(self) -> list[str]:
        if self.variant == "null":
            return []
        names = [k for k in ("phi0", "psi", "kappa_w", "kappa_c")
                 if k not in self.fixed_params]
        if self.variant == "decay":
            names.insert(0, "lam")
        return names

    def _to_params(self, u: np.ndarray) -> Params:
        if self.variant == "null":
            return Params(0.0, 0.0, 0.0, 0.0, 0.0)
        v = dict(lam=0.0, **self.fixed_params)
        for name, ui in zip(self._names(), u):
            v[name] = (float(min(np.exp(min(ui, 5.0)), _LAM_CAP)) if name == "lam"
                       else float(_sigmoid(ui)))
        return Params(v["lam"], v["phi0"], v["psi"], v["kappa_w"], v["kappa_c"])

    # -- simulate ----------------------------------------------------------

    def _run(self, p: Params, x: Inputs, reps: int, seed: int) -> Pred:
        n = x.n
        out = simulate(p, _tile(x, reps), np.random.default_rng(seed), self.fixed)
        r = lambda a: a.reshape(reps, n)
        return Pred(r(out.broke).mean(0), r(out.exploited).mean(0),
                    np.log1p(r(out.depth_km)).mean(0))

    def fit_loss(self, p: Params, x: Inputs, obs: Obs) -> float:
        """The fitting objective at parameters p.

        With R replicates, the plain loss (p_hat - y)^2 has expectation
        (p - y)^2 + p(1 - p)/R: the extra term is simulation noise, and it is
        smallest where predictions are near 0 or 1. Minimising it therefore
        favours parameters that make outcomes look certain, whatever the
        data say. `debias` subtracts an unbiased estimate of that term (and
        the analogous variance/R for log depth), so the objective estimates
        the infinite-replicate loss without bias at any R.
        """
        n, R = x.n, self.n_rep
        out = simulate(p, _tile(x, R), np.random.default_rng(self.seed), self.fixed)
        b = out.broke.reshape(R, n).astype(float)
        e = out.exploited.reshape(R, n).astype(float)
        d = np.log1p(out.depth_km.reshape(R, n))
        pb, pe, md = b.mean(0), e.mean(0), d.mean(0)
        terms = ((pb - obs.broke.astype(float)) ** 2
                 + (pe - obs.exploited.astype(float)) ** 2
                 + (md - np.log1p(obs.depth_km)) ** 2)
        if self.debias:
            terms = terms - (pb * (1 - pb) + pe * (1 - pe)) / (R - 1) \
                          - d.var(0, ddof=1) / R
        if self.w_casualty:
            if obs.casualty_ratio is None:
                raise ValueError("w_casualty > 0 needs Obs.casualty_ratio")
            clip = lambda a: np.log(np.clip(a, 0.05, 20.0))
            sim_cr = clip(out.casualty_ratio.reshape(R, n)).mean(0)
            terms = terms + self.w_casualty * (sim_cr - clip(obs.casualty_ratio)) ** 2
        return float(terms.mean())

    def fit(self, rows: list[dict], obs: Obs) -> "SimModel":
        x = inputs_from_features(rows)
        names = self._names()

        def loss(u: np.ndarray) -> float:
            return self.fit_loss(self._to_params(u), x, obs)

        if not names:
            self.params_ = self._to_params(np.array([]))
            self.train_loss_ = loss(np.array([]))
            return self

        # Space-filling start: lam log-uniform, the rest uniform on (0, 1).
        unit = qmc.LatinHypercube(d=len(names), seed=self.seed).random(self.n_search)
        starts = np.empty_like(unit)
        for j, name in enumerate(names):
            if name == "lam":
                starts[:, j] = np.log(_LAM_LO) + unit[:, j] * np.log(_LAM_HI / _LAM_LO)
            else:
                starts[:, j] = _logit(_EPS + unit[:, j] * (1 - 2 * _EPS))
        vals = np.array([loss(u) for u in starts])
        u, fbest = starts[int(np.argmin(vals))], float(vals.min())
        for i in np.argsort(vals)[: self.n_polish]:
            res = minimize(loss, starts[i], method="Nelder-Mead",
                           options={"maxiter": self.max_iter, "xatol": 1e-2,
                                    "fatol": 1e-5})
            if res.fun < fbest:
                u, fbest = res.x, float(res.fun)
        self.params_ = self._to_params(u)
        self.train_loss_ = fbest
        return self

    def predict(self, rows: list[dict]) -> Pred:
        if self.params_ is None:
            raise RuntimeError("fit first")
        # A different seed from fitting, so predictions are not tuned to the
        # fitting noise.
        return self._run(self.params_, inputs_from_features(rows),
                         self.n_rep_pred, self.seed + 1_000_003)
