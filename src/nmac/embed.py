"""Case space: embedding, analogue retrieval, novelty. ARCHITECTURE.md section 6.

Retrieval is strictly backward in time (invariant 4): a query dated t only
sees cases dated before t. The PCA axes themselves are fitted on the whole
base, which is a mild look-ahead in the coordinate system only; acceptable for
Stage 1 and stated in the brief.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np
from sklearn.decomposition import PCA

from .schema import Method, Terrain

_LOG = ("force_ratio", "front_width_km", "objective_depth_km")
_LOG1P = ("months_since_first_use",)
_LINEAR = ("warning", "countermeasures", "defender_experience",
           "reserves_in_reach", "series_position")
_METHODS = [m.value for m in Method]
_TERRAINS = [t.value for t in Terrain]


def feature_matrix(rows: list[dict]) -> np.ndarray:
    """Numeric design matrix shared by the case space and the statistical
    models: log for ratios and distances, log1p for months, ordinals as
    numbers, one-hot for method and terrain."""
    cols = []
    for k in _LOG:
        cols.append(np.log([float(r[k]) for r in rows]))
    for k in _LOG1P:
        cols.append(np.log1p([float(r[k]) for r in rows]))
    for k in _LINEAR:
        cols.append(np.array([float(r[k]) for r in rows]))
    for m in _METHODS:
        cols.append(np.array([1.0 if r["method"] == m else 0.0 for r in rows]))
    for t in _TERRAINS:
        cols.append(np.array([1.0 if r["terrain"] == t else 0.0 for r in rows]))
    return np.column_stack(cols)


@dataclass(frozen=True)
class Analogue:
    index: int          # position in the fitted base
    distance: float


@dataclass(frozen=True)
class Query:
    analogues: list[Analogue]
    novelty: float              # 1.0 = typical for the base; nan if no earlier cases
    no_good_analogue: bool


class CaseSpace:
    def __init__(self, k: int = 5, var_explained: float = 0.90, max_dim: int = 5) -> None:
        self.k, self.var_explained, self.max_dim = k, var_explained, max_dim

    def fit(self, rows: list[dict], dates: list[date]) -> "CaseSpace":
        if len(rows) != len(dates):
            raise ValueError("one date per row")
        X = feature_matrix(rows)
        self._mu = X.mean(0)
        sd = X.std(0)
        self._sd = np.where(sd > 0, sd, 1.0)   # constant columns carry no signal
        Z = (X - self._mu) / self._sd
        full = PCA().fit(Z)
        cum = np.cumsum(full.explained_variance_ratio_)
        dim = int(min(self.max_dim, np.searchsorted(cum, self.var_explained) + 1, Z.shape[1]))
        self._pca = PCA(n_components=dim).fit(Z)
        self._E = self._pca.transform(Z)
        self._dates = np.array([d.toordinal() for d in dates])
        # Calibrate novelty on the base itself: each case against its own past.
        raw = np.array([self._raw(self._E[i], self._dates[i])[1]
                        for i in range(len(rows))])
        ok = ~np.isnan(raw)
        if ok.sum() < 5:
            raise ValueError("too few cases with earlier neighbours to calibrate novelty")
        self._median = float(np.median(raw[ok]))
        self._q90 = float(np.quantile(raw[ok], 0.90)) / self._median
        self.base_novelty_ = raw / self._median
        return self

    def transform(self, rows: list[dict]) -> np.ndarray:
        return self._pca.transform((feature_matrix(rows) - self._mu) / self._sd)

    def _raw(self, e: np.ndarray, day: int) -> tuple[list[Analogue], float]:
        earlier = np.flatnonzero(self._dates < day)
        if len(earlier) == 0:
            return [], float("nan")
        d = np.linalg.norm(self._E[earlier] - e, axis=1)
        order = np.argsort(d)[: self.k]
        return ([Analogue(int(earlier[i]), float(d[i])) for i in order],
                float(d[order].mean()))

    def query(self, row: dict, on: date, groups: list[str] | None = None) -> Query:
        """Analogues and novelty for a query dated `on`.

        groups: optional group label per base row (attack ids). When given,
        analogues are the nearest k *groups*, one row each, so three sectors
        of one earlier attack do not crowd out other attacks. The novelty
        score is unaffected: it always uses the k nearest rows, as calibrated.
        """
        e = self.transform([row])[0]
        analogues, raw = self._raw(e, on.toordinal())
        nov = raw / self._median
        if groups is not None and analogues:
            earlier = np.flatnonzero(self._dates < on.toordinal())
            d = np.linalg.norm(self._E[earlier] - e, axis=1)
            seen, picked = set(), []
            for i in np.argsort(d):
                g = groups[int(earlier[i])]
                if g not in seen:
                    seen.add(g)
                    picked.append(Analogue(int(earlier[i]), float(d[i])))
                    if len(picked) == self.k:
                        break
            analogues = picked
        return Query(analogues, nov, bool(nov > self._q90) if analogues else True)
