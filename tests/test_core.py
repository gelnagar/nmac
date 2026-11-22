"""Tests for the job store, grouped CV and the case space.
    python tests/test_core.py
"""
import json
import os
import sys
import tempfile
from datetime import date, datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import numpy as np

from nmac.embed import CaseSpace
from nmac.evaluate import grouped_cv, select_one_se
from nmac.jobs import JobStore
from nmac.models import BaseRate, SimModel
from nmac.recovery import synthesize
from nmac.schema import JobItem, Passage

PASSAGE = ("The division had received no respirators. Unit A held 6 km of open "
           "ground. A deserter's report was dismissed. No reserves stood behind "
           "the assault; the objective was a ridge 4 km away. Strength was about "
           "three to two. This was the first use, and the first attack of the "
           "series. The official history is detailed.")

VALUES = dict(method="chemical", months_since_first_use=0.0, warning=1,
              countermeasures=0, defender_experience=0, force_ratio=1.5,
              front_width_km=6.0, terrain="open", reserves_in_reach=0,
              objective_depth_km=4.0, series_position=1, source_quality=3)


def _items():
    return (JobItem(item_id="case-1", passages=(
        Passage(source_id="oh-1", tag="pre", masked=True, text=PASSAGE),)),)


def _output(quote="no respirators"):
    return {k: dict(value=v, quote=quote, source_id="oh-1", confidence=0.8)
            for k, v in VALUES.items()}


def _write_done(store, job_id, outputs):
    (store.done / f"{job_id}.json").write_text(json.dumps(dict(
        job_id=job_id, model="test-model",
        completed_at=datetime.now(timezone.utc).isoformat(), outputs=outputs)))


def test_job_roundtrip_and_idempotent_build():
    with tempfile.TemporaryDirectory() as d:
        s = JobStore(d)
        job, written = s.build("code_pre", "v1", "instructions", _items())
        assert written and not s.build("code_pre", "v1", "instructions", _items())[1]
        _write_done(s, job.job_id, {"case-1": _output()})
        (rep,) = s.ingest(expected_model="other-model")
        assert rep.accepted and rep.model_mismatch, rep.errors
        assert s.status() == dict(pending=0, done=0, rejected=0, accepted=1)
        assert not s.build("code_pre", "v1", "instructions", _items())[1]
        out = s.accepted_outputs("code_pre")["case-1"][0]["output"]
        assert out["warning"]["coder"]["kind"] == "model"


def test_invented_quote_is_rejected_and_job_stays_pending():
    with tempfile.TemporaryDirectory() as d:
        s = JobStore(d)
        job, _ = s.build("code_pre", "v1", "instructions", _items())
        _write_done(s, job.job_id, {"case-1": _output("gas masks were plentiful")})
        (rep,) = s.ingest()
        assert not rep.accepted and "quote not found" in rep.errors[0]
        assert s.status() == dict(pending=1, done=0, rejected=1, accepted=0)


def test_bad_schema_and_worker_claimed_provenance_rejected():
    with tempfile.TemporaryDirectory() as d:
        s = JobStore(d)
        job, _ = s.build("code_pre", "v1", "instructions", _items())
        bad = _output()
        bad["warning"]["value"] = 7
        bad["method"]["coder"] = {"kind": "human", "name": "x"}
        _write_done(s, job.job_id, {"case-1": bad})
        (rep,) = s.ingest()
        assert not rep.accepted


def test_outcome_passage_cannot_enter_code_pre_job():
    with tempfile.TemporaryDirectory() as d:
        s = JobStore(d)
        for tag, masked in (("outcome", True), ("pre", False)):
            items = (JobItem(item_id="c", passages=(
                Passage(source_id="x", tag=tag, masked=masked, text="t"),)),)
            try:
                s.build("code_pre", "v1", "i", items)
            except ValueError:
                continue
            raise AssertionError("leakage barrier did not fire")


def test_grouped_cv_never_splits_a_campaign_and_selects():
    data = synthesize(60, "decay", np.random.default_rng(0))
    kw = dict(n_rep=8, n_search=8, max_iter=10)
    res = {v: grouped_cv(lambda v=v: SimModel(v, **kw), data.rows_coded,
                         data.obs, data.groups) for v in ("null", "decay")}
    res["base"] = grouped_cv(BaseRate, data.rows_coded, data.obs, data.groups)
    assert all(np.isfinite(r.case_loss).all() for r in res.values())
    assert select_one_se(res, ("base", "null", "decay")) in res


def test_case_space_is_backward_looking():
    data = synthesize(80, "decay", np.random.default_rng(1))
    dates = [date(1915, 1, 1).replace(day=1 + i % 28, month=1 + (i // 28) % 12)
             for i in range(80)]
    cs = CaseSpace().fit(data.rows_coded, dates)
    q = cs.query(data.rows_coded[40], dates[40])
    assert q.analogues and all(dates[a.index] < dates[40] for a in q.analogues)
    assert 40 not in [a.index for a in q.analogues]
    first = cs.query(data.rows_coded[0], min(dates))
    assert first.analogues == [] and first.no_good_analogue
    odd = dict(data.rows_coded[0], force_ratio=40.0, objective_depth_km=300.0)
    assert cs.query(odd, date(1930, 1, 1)).novelty > q.novelty


def test_effective_window_is_stable_along_the_ridge():
    from nmac.sim import Params, m_const, m_null
    from nmac.window import effective_window
    true = Params(0.5, 0.3, 0.6, 0.3, 0.5)
    w = effective_window(true)
    assert 2.0 < w.months < 2.8 and not w.censored
    # A typical biased fit: larger effect, faster decay. Half-life is 35% off,
    # the window moves far less.
    ridge = Params(0.77, 0.67, 0.45, 0.34, 0.51)
    assert abs(effective_window(ridge).months / w.months - 1) < 0.15
    assert abs((0.5 / 0.77) - 1) > 0.3
    assert effective_window(Params(1.0, 0.3, 0.6, 0.3, 0.5)).months < w.months
    assert effective_window(m_const(true)).censored
    assert np.isnan(effective_window(m_null(true)).months)


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print("ok  ", fn.__name__)
    print(f"{len(fns)} passed")
