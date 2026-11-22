"""Grouped cross-validation and model selection. ARCHITECTURE.md D4, section 5.

Here: the parts everything else depends on. Calibration curves, kappa, the
fame split and novelty AUC are added per HANDOFF.md.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

import numpy as np
from sklearn.model_selection import GroupKFold, LeaveOneGroupOut

from .models import Model, Obs, Pred, loss_terms


@dataclass(frozen=True)
class CVResult:
    pred: Pred                  # out-of-fold predictions, in input order
    case_loss: np.ndarray       # per case
    fold_loss: np.ndarray       # per fold (mean over that fold's cases)

    @property
    def loss(self) -> float:
        return float(self.case_loss.mean())

    @property
    def se(self) -> float:
        """Standard error across folds: folds, not cases, are the independent
        units because cases within a campaign are correlated."""
        k = len(self.fold_loss)
        return float(self.fold_loss.std(ddof=1) / np.sqrt(k)) if k > 1 else float("inf")


def grouped_cv(make_model: Callable[[], Model], rows: list[dict], obs: Obs,
               groups: Sequence, n_splits: int = 5) -> CVResult:
    """`groups` (campaign ids) is required and has no default: invariant 3."""
    groups = np.asarray(groups)
    if len(groups) != len(rows):
        raise ValueError("groups must have one entry per row")
    n_groups = len(np.unique(groups))
    if n_groups < 2:
        raise ValueError("need at least two campaigns to cross-validate")
    splitter = LeaveOneGroupOut() if n_groups <= n_splits else GroupKFold(n_splits)

    n = len(rows)
    pb, pe, ld = (np.full(n, np.nan) for _ in range(3))
    fold_loss = []
    for train, test in splitter.split(np.zeros(n), groups=groups):
        assert not set(groups[train]) & set(groups[test])
        m = make_model().fit([rows[i] for i in train], obs.take(train))
        p = m.predict([rows[i] for i in test])
        pb[test], pe[test], ld[test] = p.p_broke, p.p_exploited, p.log_depth
        fold_loss.append(loss_terms(p, obs.take(test)).mean())
    pred = Pred(pb, pe, ld)
    return CVResult(pred, loss_terms(pred, obs), np.array(fold_loss))


def calibration(pred_p: np.ndarray, y: np.ndarray, bins: int = 5) -> list[dict]:
    """Equal-width bins of predicted probability: mean prediction against the
    observed frequency, for a reliability table or curve."""
    pred_p, y = np.asarray(pred_p, float), np.asarray(y, float)
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(pred_p, edges[1:-1]), 0, bins - 1)
    out = []
    for b in range(bins):
        m = idx == b
        if m.any():
            out.append({"bin": (float(edges[b]), float(edges[b + 1])), "n": int(m.sum()),
                        "mean_pred": float(pred_p[m].mean()),
                        "observed": float(y[m].mean())})
    return out


ORDINAL_FIELDS = ("warning", "countermeasures", "defender_experience",
                  "reserves_in_reach", "source_quality")
CATEGORICAL_FIELDS = ("method", "terrain", "exploited", "broke")


def cohen_kappa_by_field(coded_a: list[dict], coded_b: list[dict]) -> dict[str, float]:
    """Agreement between two codings of the same cases, field by field.
    Ordinals use quadratic-weighted kappa (an off-by-one disagreement counts
    less than off-by-three); categoricals use plain kappa. Inputs are plain
    value dicts; only fields present in both codings are scored. Numeric
    fields (force ratio, distances) are not kappa fields; compare them with
    `numeric_agreement`."""
    from sklearn.metrics import cohen_kappa_score
    out = {}
    for f in ORDINAL_FIELDS + CATEGORICAL_FIELDS:
        pairs = [(a[f], b[f]) for a, b in zip(coded_a, coded_b) if f in a and f in b]
        if len(pairs) < 2:
            continue
        xa, xb = [str(p[0]) for p in pairs], [str(p[1]) for p in pairs]
        if len(set(xa) | set(xb)) < 2:
            out[f] = 1.0               # both coders used one value throughout
            continue
        if f in ORDINAL_FIELDS:
            out[f] = float(cohen_kappa_score([int(p[0]) for p in pairs],
                                             [int(p[1]) for p in pairs],
                                             weights="quadratic"))
        else:
            out[f] = float(cohen_kappa_score(xa, xb))
    return out


def numeric_agreement(coded_a: list[dict], coded_b: list[dict],
                      fields=("force_ratio", "front_width_km", "objective_depth_km",
                              "months_since_first_use")) -> dict[str, float]:
    """Median absolute log-ratio between codings (0.1 ~ 10% apart)."""
    out = {}
    for f in fields:
        v = [(float(a[f]), float(b[f])) for a, b in zip(coded_a, coded_b)
             if f in a and f in b]
        if v:
            out[f] = float(np.median([abs(np.log1p(x) - np.log1p(y)) for x, y in v]))
    return out


def by_fame(case_loss: np.ndarray, fame: Sequence[int]) -> dict[int, dict]:
    """Loss split by fame tier (D7). A much lower loss on famous cases than
    on obscure ones points to memorisation."""
    case_loss, fame = np.asarray(case_loss), np.asarray(fame)
    return {int(t): {"n": int((fame == t).sum()), "loss": float(case_loss[fame == t].mean())}
            for t in sorted(set(fame.tolist()))}


def novelty_auc(novelty: np.ndarray, is_first_use: np.ndarray) -> float:
    """How well the novelty score ranks first uses above other cases.
    Cases with no earlier neighbours (nan novelty) are excluded."""
    from sklearn.metrics import roc_auc_score
    novelty, y = np.asarray(novelty, float), np.asarray(is_first_use, bool)
    ok = ~np.isnan(novelty)
    if len(set(y[ok].tolist())) < 2:
        return float("nan")
    return float(roc_auc_score(y[ok], novelty[ok]))


def select_one_se(results: dict[str, CVResult], simplest_first: Sequence[str]) -> str:
    """One-standard-error rule: the simplest model whose CV loss is within one
    SE of the best. Without it, nested models (null < const < decay) tie on
    data from the simpler one and selection becomes a coin flip."""
    best = min(results, key=lambda k: results[k].loss)
    bar = results[best].loss + results[best].se
    for name in simplest_first:
        if results[name].loss <= bar:
            return name
    return best
