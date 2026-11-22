"""Behavioural tests for the simulator. Runnable with pytest, or directly:
    python tests/test_sim.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import numpy as np

from nmac.links import inputs_from_features
from nmac.sim import Params, m_null, simulate, simulate_replicates

P = Params(lam=0.5, phi0=0.3, psi=0.6, kappa_w=0.3, kappa_c=0.7)
REPS = 2000


def row(**kw):
    base = dict(method="chemical", months_since_first_use=0.0, warning=1,
                countermeasures=0, defender_experience=0, force_ratio=1.5,
                front_width_km=6.5, terrain="open", reserves_in_reach=0,
                objective_depth_km=4.0, series_position=1)
    base.update(kw)
    return base


def rates(r, p=P):
    out = simulate_replicates(p, inputs_from_features([r]), seed=1, n_rep=REPS)
    return out.broke.mean(), out.exploited.mean(), float(np.median(out.depth_km))


def test_ypres_pattern_breaks_without_exploitation():
    # First use, no countermeasures, no reserves, shallow objective.
    broke, exploited, depth = rates(row())
    assert broke > 0.95
    assert exploited == 0.0
    assert 2.0 < depth <= 4.5


def test_reserves_turn_a_break_into_exploitation():
    _, exploited, depth = rates(row(reserves_in_reach=3, objective_depth_km=25.0))
    assert exploited > 0.4
    assert depth > 8.0


def test_novelty_decays_over_a_series():
    months = [0.0, 1.0, 3.0, 6.0, 12.0]
    b = [rates(row(months_since_first_use=m))[0] for m in months]
    assert all(x >= y for x, y in zip(b, b[1:])), b
    assert b[0] - b[-1] > 0.5, b


def test_countermeasures_erode_the_effect():
    assert rates(row(countermeasures=3))[0] < rates(row(countermeasures=0))[0] - 0.3


def test_control_matches_null_model():
    ctrl = rates(row(method="none"))
    null = rates(row(), p=m_null(P))
    assert ctrl == null


def test_defender_advantage_threshold():
    # Without novelty the attacker needs roughly sqrt(b0/a0) ~ 1.73 to win.
    low = rates(row(method="none", force_ratio=1.2))[0]
    high = rates(row(method="none", force_ratio=3.0))[0]
    assert low < 0.1 and high > 0.9, (low, high)


def test_common_random_numbers_and_determinism():
    x = inputs_from_features([row(), row(method="none")])
    a = simulate(P, x, np.random.default_rng(7))
    b = simulate(P, x, np.random.default_rng(7))
    assert np.array_equal(a.depth_km, b.depth_km)
    # A small parameter change gives a small output change under the same seed.
    p2 = Params(P.lam, P.phi0 + 1e-6, P.psi, P.kappa_w, P.kappa_c)
    c = simulate(p2, x, np.random.default_rng(7))
    assert np.allclose(a.depth_km, c.depth_km, atol=1e-3)


def test_casualty_ratio_favours_attacker_at_full_novelty():
    x_new = inputs_from_features([row()])
    x_old = inputs_from_features([row(months_since_first_use=12.0)])
    new = np.median(simulate_replicates(P, x_new, 3, REPS).casualty_ratio)
    old = np.median(simulate_replicates(P, x_old, 3, REPS).casualty_ratio)
    assert new < old


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print("ok  ", fn.__name__)
    print(f"{len(fns)} passed")
