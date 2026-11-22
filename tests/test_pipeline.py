"""End-to-end: example sources -> jobs -> (stand-in worker) -> ingest ->
assemble -> case base -> brief. Plus the statistical models, evaluation
helpers and masking.
    python tests/test_pipeline.py
"""
import json
import os
import sys
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import numpy as np

from nmac.assemble import assemble, load_cases
from nmac.casebase import CaseBase
from nmac.evaluate import (by_fame, calibration, cohen_kappa_by_field, grouped_cv,
                           novelty_auc)
from nmac.examples import write_examples
from nmac.jobs import JobStore
from nmac.masking import mask
from nmac.models import BaseRate
from nmac.models_stat import ForceRatioOnly, KNNModel, LogisticModel
from nmac.recovery import synthesize
from nmac.sources import build_jobs

ROOT = Path(__file__).resolve().parents[1]

PRE = {
    "example-gas-first-use": dict(
        method=("chemical", "cylinders"), months_since_first_use=(0.0, "first time the method"),
        warning=(1, "judged the report unreliable"), countermeasures=(0, "no respirators"),
        defender_experience=(0, "never encountered gas"),
        force_ratio=(1.5, "three battalions for every two"), front_width_km=(6.0, "about 6 km"),
        terrain=("open", "open, gently"), reserves_in_reach=(0, "no reserves were placed"),
        objective_depth_km=(3.0, "about 3 km away"), series_position=(1, "first time"),
        source_quality=(2, "FICTIONAL EXAMPLE")),
    "example-control": dict(
        method=("none", "No new weapon"), months_since_first_use=(0.0, "No new weapon"),
        warning=(0, "No new weapon"), countermeasures=(0, "No new weapon"),
        defender_experience=(0, "No new weapon"), force_ratio=(2.0, "twice"),
        front_width_km=(2.0, "about 2 km"), terrain=("broken", "broken, wooded"),
        reserves_in_reach=(1, "one brigade in reserve"),
        objective_depth_km=(1.5, "1.5 km beyond"), series_position=(1, "attacked"),
        source_quality=(2, "a war diary")),
}
OUT = {
    "example-gas-first-use": dict(depth_km=(3.0, "about 3 km"),
                                  broke=(True, "abandoned their trenches"),
                                  exploited=(False, "made no attempt to push on"),
                                  casualty_ratio=(0.33, "roughly a third")),
    "example-control": dict(depth_km=(0.4, "roughly 400 metres"),
                            broke=(False, "The line did not"),
                            exploited=(False, "did not"),
                            casualty_ratio=(3.0, "about three times")),
}


def _stand_in_worker(store: JobStore, answers: dict):
    """What a session following WORKER.md would write: a value, an exact quote
    and the source id for every field."""
    for path in sorted(store.pending.glob("*.json")):
        job = json.loads(path.read_text(encoding="utf-8"))
        outputs = {}
        for it in job["items"]:
            sid = it["passages"][0]["source_id"]
            outputs[it["item_id"]] = {
                k: dict(value=v, quote=q, source_id=sid, confidence=0.7)
                for k, (v, q) in answers[store.case_id(it["item_id"])].items()}
        (store.done / path.name).write_text(json.dumps(dict(
            job_id=job["job_id"], model="stand-in", outputs=outputs,
            completed_at=datetime.now(timezone.utc).isoformat())), encoding="utf-8")


def test_masking_hides_names_and_dates_but_keeps_relative_time():
    t = mask("On 9 March 1916 the 41st Division held Vierhoek; three weeks later, "
             "in 1916, the 41st division left vierhoek.",
             [("UNIT", "41st Division"), ("PLACE", "Vierhoek")])
    assert "1916" not in t and "March" not in t and "Vierhoek" not in t.title()
    assert t.count("UNIT_1") == 2 and t.count("PLACE_1") == 2
    assert "three weeks later" in t
    v = mask("The 47th Division attacked; the 47th held.",
             [("UNIT", "47th Division | the 47th")])
    assert v == "The UNIT_1 attacked; UNIT_1 held.", v


def test_masking_closes_the_pl4_leaks():
    """PL4: unit numbers missed by the names list and days of the month are
    masked; ordinals describing a defence or plan are kept; listed names keep
    their echelon; pre passages carry an opaque source id."""
    from nmac.sources import load_passages, source_label
    t = mask("The 25th Brigade and the 24th went in on the night of the 23rd-24th, "
             "with the 80th-85th Brigades behind, against the 2nd line and the 1st objective.",
             [("BRIGADE", "25th Brigade")])
    for leak in ("25th", "24th", "23rd", "80th", "85th"):
        assert leak not in t, t
    assert "BRIGADE_1" in t and "2nd line" in t and "1st objective" in t, t
    with tempfile.TemporaryDirectory() as d:
        _write(Path(d) / "sources/c1/pre/01.md", "source_id: boh-ii-p376\nText.")
        (p,) = load_passages(d, "c1", "pre")
        assert "376" not in p.source_id and source_label(d, "c1", p.source_id) == "boh-ii-p376"


def test_mask_tokens_are_stable_across_an_items_passages():
    from nmac.sources import load_passages
    with tempfile.TemporaryDirectory() as d:
        _write(Path(d) / "sources/c1/names.txt", "PLACE: Ypres\nPLACE: Loos\n")
        _write(Path(d) / "sources/c1/pre/01.md", "source_id: a\nGas first used at Ypres.")
        _write(Path(d) / "sources/c1/pre/02.md", "source_id: b\nThe attack on Loos; masks of the Ypres type.")
        p1, p2 = (p.text for p in load_passages(d, "c1", "pre"))
        ypres = p1.split(" at ")[1].rstrip(".")
        assert ypres in p2 and p2.count("PLACE_") == 2 and ypres != p2.split(" on ")[1].split(";")[0]


def test_examples_to_cases_end_to_end():
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "prompts").symlink_to(ROOT / "prompts", target_is_directory=True) \
            if hasattr(os, "symlink") and os.name != "nt" else \
            __import__("shutil").copytree(ROOT / "prompts", Path(d) / "prompts")
        write_examples(d)
        r = build_jobs(d, "code_pre")
        assert r["items"] == 2 and r["jobs_written"] == 1
        pre_job = json.loads(next(JobStore(d).pending.glob("*.json")).read_text("utf-8"))
        text = pre_job["items"][0]["passages"][0]["text"]
        assert "Kastelburg" not in text and "1916" not in text      # masked
        store = JobStore(d)
        item_ids = [it["item_id"] for it in pre_job["items"]]
        case_ids_ = [store.case_id(i) for i in item_ids]
        assert sorted(case_ids_) == sorted(PRE)                      # maps back
        assert all(i.startswith("item-") and not any(c in i for c in PRE)
                   for i in item_ids)                              # names nothing
        _stand_in_worker(store, PRE)
        assert all(x.accepted for x in store.ingest())
        assert sorted(store.accepted_outputs("code_pre")) == sorted(PRE)
        again = build_jobs(d, "code_pre")                          # not re-issued
        assert again["jobs_written"] == 0 and sorted(again["already_accepted"]) == sorted(PRE)
        build_jobs(d, "code_outcome")
        _stand_in_worker(store, OUT)
        assert all(x.accepted for x in store.ingest())
        rep = assemble(d)
        assert sorted(rep["written"]) == sorted(PRE), rep
        cases = load_cases(d)
        base = CaseBase.from_cases(cases)
        i = base.index("example-gas-first-use")
        assert base.rows[i]["method"] == "chemical" and base.obs.broke[i]
        assert cases[0].pre.warning.coder.kind == "model"


SHARED = ("source_id: fic-attack-p1\n"
          "FICTIONAL. Chlorine from cylinders, first time the method was used. The "
          "defenders had no respirators and had never met gas. A deserter's warning "
          "was ignored. Open ground. No reserves stood behind the assault. Force "
          "about three to two overall, on a 6 km front, objective 3 km. Detailed "
          "official history.")
NORTH_PRE = ("source_id: fic-north-p2\n"
             "FICTIONAL. In the northern sector the attackers were two to one on a "
             "front of 2 km, aiming 4 km deep.")
NORTH_OUT = "source_id: fic-north-p3\nFICTIONAL. The north broke; the attackers gained 4 km."
SOUTH_OUT = "source_id: fic-south-p3\nFICTIONAL. The south held; barely 0.5 km was taken."

SECTOR_PRE = {"atk1": dict(
    method=("chemical", "Chlorine"), months_since_first_use=(0.0, "first time"),
    warning=(1, "warning was ignored"), countermeasures=(0, "no respirators"),
    defender_experience=(0, "never met gas"), force_ratio=(1.5, "three to two"),
    front_width_km=(6.0, "6 km front"), terrain=("open", "Open ground"),
    reserves_in_reach=(0, "No reserves"), objective_depth_km=(3.0, "objective 3 km"),
    series_position=(1, "first time"), source_quality=(3, "official history"))}
SECTOR_LOCAL = {"atk1-north": dict(force_ratio=(2.0, "two to one"),
                                   front_width_km=(2.0, "2 km"),
                                   objective_depth_km=(4.0, "4 km deep"),
                                   warning=(2, "In the northern sector"))}
SECTOR_OUT = {"atk1-north": dict(depth_km=(4.0, "gained 4 km"), broke=(True, "north broke"),
                                 exploited=(False, "gained 4 km")),
              "atk1-south": dict(depth_km=(0.5, "0.5 km"), broke=(False, "south held"),
                                 exploited=(False, "south held"))}


def _write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_split_attack_shares_pre_coding_and_codes_sectors_locally():
    import shutil
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        shutil.copytree(ROOT / "prompts", d / "prompts")
        _write(d / "sources/atk1/names.txt", "PLACE: Kastelburg\n")
        _write(d / "sources/atk1/pre/01.md", SHARED)
        _write(d / "sources/atk1-north/pre/01.md", NORTH_PRE)
        _write(d / "sources/atk1-north/outcome/01.md", NORTH_OUT)
        _write(d / "sources/atk1-south/outcome/01.md", SOUTH_OUT)
        for s in ("north", "south"):
            _write(d / f"data/meta/atk1-{s}.json", json.dumps(dict(
                name=f"FICTIONAL attack 1, {s}", date="1916-03-09",
                campaign_id="fic-1916", attack_id="atk1", sector=s, kind="novel", fame=1)))
        store = JobStore(d)
        assert build_jobs(d, "code_pre")["items"] == 1          # the attack, once
        _stand_in_worker(store, SECTOR_PRE)
        assert all(x.accepted for x in store.ingest())
        r = build_jobs(d, "code_sector")
        assert r["items"] == 1 and r["skipped_no_passages"] == ["atk1-south"]
        _stand_in_worker(store, SECTOR_LOCAL)
        assert all(x.accepted for x in store.ingest())
        assert build_jobs(d, "code_outcome")["items"] == 2      # per sector
        _stand_in_worker(store, SECTOR_OUT)
        assert all(x.accepted for x in store.ingest())

        rep = assemble(d)
        assert sorted(rep["written"]) == ["atk1-north", "atk1-south"], rep
        # north omitted (null) two local fields: those are inherited and
        # logged; south had no sector passages, so all six are.
        assert rep["local_fallback"] == {
            "atk1-north": ["countermeasures", "defender_experience"],
            "atk1-south": ["warning", "countermeasures", "defender_experience",
                           "force_ratio", "front_width_km", "objective_depth_km"]}, rep
        cases = {c.case_id: c for c in load_cases(d)}
        n, s = cases["atk1-north"], cases["atk1-south"]
        assert n.pre.force_ratio.value == 2.0 and s.pre.force_ratio.value == 1.5
        assert n.pre.warning.value == 2 and s.pre.warning.value == 1
        assert n.pre.countermeasures == s.pre.countermeasures   # one shared coding
        assert n.outcomes.broke.value and not s.outcomes.broke.value
        base = CaseBase.from_cases(list(cases.values()))
        assert base.attacks == ["atk1", "atk1"]
        assert len(base.without(0)) == 0                        # siblings dropped


def _edit_done(store: JobStore, case: str, edit):
    """Apply edit(outputs_for_case) to the worker result for one case."""
    for path in store.done.glob("*.json"):
        res = json.loads(path.read_text(encoding="utf-8"))
        for iid, out in res["outputs"].items():
            if store.case_id(iid) == case:
                edit(out)
        path.write_text(json.dumps(res), encoding="utf-8")


def test_null_needs_a_reason_and_low_confidence_counts_as_missing():
    """P20: a null numeric field needs a missing_reason; a numeric value under
    the confidence floor is dropped; a missing whole-attack value makes the
    row incomplete."""
    import shutil
    with tempfile.TemporaryDirectory() as d:
        shutil.copytree(ROOT / "prompts", Path(d) / "prompts")
        write_examples(d)
        store = JobStore(d)
        build_jobs(d, "code_pre")
        _stand_in_worker(store, PRE)
        _edit_done(store, "example-control", lambda o: o.update(force_ratio=None))
        rep = store.ingest()
        assert not rep[0].accepted and "missing_reason" in rep[0].errors[0], rep

        _stand_in_worker(store, PRE)
        def null_and_guess(o):
            o["force_ratio"] = None
            o["missing_reasons"] = {"force_ratio": "no defenders named"}
            o["front_width_km"]["confidence"] = 0.1
        _edit_done(store, "example-control", null_and_guess)
        assert all(x.accepted for x in store.ingest())
        build_jobs(d, "code_outcome")
        _stand_in_worker(store, OUT)
        assert all(x.accepted for x in store.ingest())
        rep = assemble(d)
        assert rep["written"] == ["example-gas-first-use"], rep
        assert rep["incomplete"]["example-control"] == ["pre.force_ratio",
                                                        "pre.front_width_km"], rep
        assert rep["below_floor"] == {"example-control": ["front_width_km=2.0 @0.1"]}, rep
        # A row written by an earlier run that is now incomplete must not stay behind.
        stale = Path(d) / "data" / "cases" / "example-control.json"
        stale.write_text("{}", encoding="utf-8")
        rep = assemble(d)
        assert rep["removed"] == ["example-control"] and not stale.exists(), rep
        assert [c.case_id for c in load_cases(d)] == ["example-gas-first-use"]


def test_neighbour_of_only_on_controls():
    from nmac.schema import Case
    c = json.loads(next((ROOT / "data/cases").glob("loos15-0925-d01.json"))
                   .read_text(encoding="utf-8"))
    assert Case.model_validate(c).row_basis == "attacker"
    try:
        Case.model_validate({**c, "neighbour_of": "x"})
    except ValueError:
        return
    raise AssertionError("a novel row accepted neighbour_of")


def test_sector_job_cannot_carry_outcome_text():
    from nmac.schema import JobItem, Passage
    with tempfile.TemporaryDirectory() as d:
        items = (JobItem(item_id="x", passages=(
            Passage(source_id="s", tag="outcome", masked=True, text="t"),)),)
        try:
            JobStore(d).build("code_sector", "v1", "i", items)
        except ValueError:
            return
        raise AssertionError("leakage barrier did not fire for code_sector")


def test_demo_sectors_and_one_analogue_per_attack():
    from nmac.embed import CaseSpace
    b = CaseBase.demo(n=150, seed=4, sectors=3)
    assert len(set(b.attacks)) < len(b) and b.ids[0].endswith("-s1")
    cs = CaseSpace().fit(b.rows, b.dates)
    i = len(b) - 1
    res = cs.query(b.rows[i], b.dates[i], groups=b.attacks)
    got = [b.attacks[a.index] for a in res.analogues]
    assert len(got) == len(set(got)) == 5
    assert all(b.dates[a.index] < b.dates[i] for a in res.analogues)
    assert all(b.attacks[j] != b.attacks[i] for j in range(len(b.without(i))))


def test_statistical_models_and_evaluation_helpers():
    data = synthesize(120, "decay", np.random.default_rng(2))
    losses = {M.__name__: grouped_cv(M, data.rows_coded, data.obs, data.groups).loss
              for M in (BaseRate, ForceRatioOnly, LogisticModel, KNNModel)}
    assert losses["LogisticModel"] < losses["BaseRate"], losses
    r = grouped_cv(LogisticModel, data.rows_coded, data.obs, data.groups)
    cal = calibration(r.pred.p_broke, data.obs.broke)
    assert sum(c["n"] for c in cal) == 120
    assert set(by_fame(r.case_loss, np.arange(120) % 3 + 1)) == {1, 2, 3}
    k = cohen_kappa_by_field(data.rows_true, data.rows_coded)
    assert 0.5 < k["countermeasures"] <= 1.0 and k["method"] == 1.0
    assert novelty_auc(np.array([0.1, 0.9, np.nan, 0.8]), np.array([0, 1, 1, 1])) == 1.0


def test_single_class_fold_falls_back_to_base_rate():
    data = synthesize(40, "null", np.random.default_rng(3))
    obs = type(data.obs)(data.obs.depth_km, np.zeros(40, bool), np.zeros(40, bool))
    p = LogisticModel().fit(data.rows_coded, obs).predict(data.rows_coded)
    assert np.all(p.p_exploited == 0.0)


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print("ok  ", fn.__name__)
    print(f"{len(fns)} passed")
