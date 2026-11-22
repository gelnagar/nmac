"""Feature dict -> simulator inputs. Every modelling assumption about how coded
features map to simulator quantities lives here and nowhere else.

Input rows are the plain dicts from schema.case_features / Scenario.to_features.

Assumptions (Stage 1):
- Ordinals 0-3 are treated as equally spaced: x / 3.
- `defender_experience` is not passed to the simulator. It overlaps heavily
  with months_since_first_use and countermeasures; it is used by the
  statistical models and the embedding only.
- `terrain` and `front_width_km` are likewise statistical-model-only.
"""
from __future__ import annotations

import numpy as np

from .sim import Inputs


def inputs_from_features(rows: list[dict]) -> Inputs:
    f = lambda k: np.array([float(r[k]) for r in rows])
    return Inputs(
        novel=np.array([0.0 if r["method"] == "none" else 1.0 for r in rows]),
        tau_months=f("months_since_first_use"),
        warning=f("warning") / 3.0,
        counter=f("countermeasures") / 3.0,
        force_ratio=f("force_ratio"),
        reserves=f("reserves_in_reach") / 3.0,
        objective_depth_km=f("objective_depth_km"),
    )
