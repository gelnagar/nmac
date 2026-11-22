"""Statistical models and baselines (HANDOFF T2).

Same interface as models.py: fit(rows, obs) -> self; predict(rows) -> Pred.
All use embed.feature_matrix so every model sees the same features.
"""
from __future__ import annotations

import numpy as np
from sklearn.linear_model import LogisticRegression, Ridge

from .embed import feature_matrix
from .models import Obs, Pred


class _Scaler:
    def fit(self, X: np.ndarray) -> "_Scaler":
        self.mu = X.mean(0)
        sd = X.std(0)
        self.sd = np.where(sd > 0, sd, 1.0)
        return self

    def __call__(self, X: np.ndarray) -> np.ndarray:
        return (X - self.mu) / self.sd


class _Binary:
    """Logistic regression that falls back to the training rate when a
    training fold contains only one class."""

    def __init__(self, C: float) -> None:
        self.C = C

    def fit(self, Z: np.ndarray, y: np.ndarray) -> "_Binary":
        y = y.astype(int)
        if len(np.unique(y)) < 2:
            self.const, self.m = float(y.mean()), None
        else:
            self.const, self.m = None, LogisticRegression(C=self.C, max_iter=2000).fit(Z, y)
        return self

    def predict(self, Z: np.ndarray) -> np.ndarray:
        if self.m is None:
            return np.full(len(Z), self.const)
        return self.m.predict_proba(Z)[:, 1]


class LogisticModel:
    """L2 logistic regression for broke and exploited, ridge for log1p depth."""

    def __init__(self, C: float = 1.0, alpha: float = 1.0) -> None:
        self.C, self.alpha = C, alpha

    def _X(self, rows: list[dict]) -> np.ndarray:
        return feature_matrix(rows)

    def fit(self, rows, obs: Obs):
        X = self._X(rows)
        self.sc = _Scaler().fit(X)
        Z = self.sc(X)
        self.b = _Binary(self.C).fit(Z, obs.broke)
        self.e = _Binary(self.C).fit(Z, obs.exploited)
        self.d = Ridge(alpha=self.alpha).fit(Z, np.log1p(obs.depth_km))
        return self

    def predict(self, rows) -> Pred:
        Z = self.sc(self._X(rows))
        return Pred(self.b.predict(Z), self.e.predict(Z), self.d.predict(Z))


class ForceRatioOnly(LogisticModel):
    """The traditional baseline: outcomes from the strength ratio alone."""

    def _X(self, rows):
        return np.log([[float(r["force_ratio"])] for r in rows])


class KNNModel:
    """Average outcome of the k most similar training cases."""

    def __init__(self, k: int = 5) -> None:
        self.k = k

    def fit(self, rows, obs: Obs):
        X = feature_matrix(rows)
        self.sc = _Scaler().fit(X)
        self.Z = self.sc(X)
        self.obs = obs
        return self

    def predict(self, rows) -> Pred:
        Z = self.sc(feature_matrix(rows))
        k = min(self.k, len(self.Z))
        d = np.linalg.norm(Z[:, None, :] - self.Z[None, :, :], axis=2)
        nn = np.argsort(d, axis=1)[:, :k]
        return Pred(self.obs.broke.astype(float)[nn].mean(1),
                    self.obs.exploited.astype(float)[nn].mean(1),
                    np.log1p(self.obs.depth_km)[nn].mean(1))
