"""PL5: the pilot report's numbers (PILOT.md measures, P21 primary and check fits).

  python tools/pl5.py [--boot 200]   -> out/pl5.json (read by the report page)

Primary fit: data/cases as assembled (complete rows only, P20).
Check fit (P21): rows missing at most two pre fields and no outcome get those
fields imputed in the model input only (median of earlier complete rows,
invariant 4), via a scratch copy of the data; data/ is not touched.
Model comparison: leave-campaigns-out cross-validation (invariant 3).
Window: the effective window at the default Reference, fixed and fitted
countermeasure erosion (D9), with a campaign bootstrap for the fixed fit.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from collections import defaultdict
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np  # noqa: E402

from nmac.assemble import assemble, load_cases  # noqa: E402
from nmac.casebase import CaseBase  # noqa: E402
from nmac.evaluate import by_fame, grouped_cv  # noqa: E402
from nmac.jobs import JobStore  # noqa: E402
from nmac.models import BaseRate, SimModel  # noqa: E402
from nmac.models_stat import ForceRatioOnly, KNNModel, LogisticModel  # noqa: E402
from nmac.schema import NULLABLE_PRE  # noqa: E402
from nmac.window import Reference, bootstrap_window, effective_window  # noqa: E402

KAPPA_C = 0.5
INT_FIELDS = {"warning", "countermeasures", "defender_experience", "reserves_in_reach",
              "series_position"}
NOW = "2026-11-18T12:00:00Z"
P28_DROPPED = {"casualty_ratio"}                       # no longer coded (P28)
P29_FIELDS = {"objective_depth_km", "reserves_in_reach"}  # null = from map/gold (P29)
P29_FROM = {"code_pre": "v6", "code_sector": "v6", "code_outcome": "v9"}


def models(seed=0):
    return {"Base rate": BaseRate, "Force ratio only": ForceRatioOnly, "Logistic": LogisticModel,
            "Nearest neighbours": KNNModel,
            f"Sim, erosion fixed {KAPPA_C}": lambda: SimModel("decay", seed=seed, kappa_c_fixed=KAPPA_C),
            "Sim, erosion fitted": lambda: SimModel("decay", seed=seed)}


def fit_report(base: CaseBase, boot: int, seed=0):
    out = dict(n=len(base), campaigns=len(set(base.campaigns.tolist())),
               attacks=len(set(base.attacks)), kinds=dict(zip(*np.unique(base.kinds, return_counts=True))))
    out["kinds"] = {k: int(v) for k, v in out["kinds"].items()}
    cv = {}
    for name, make in models(seed).items():
        r = grouped_cv(make, base.rows, base.obs, base.campaigns)
        cv[name] = dict(loss=round(float(r.loss), 3), se=round(float(r.se), 3),
                        fame={int(k): round(float(v["loss"]), 3) for k, v in by_fame(r.case_loss, base.fame).items()})
    out["cv"] = cv
    ref = Reference()
    m_fix = SimModel("decay", seed=seed, kappa_c_fixed=KAPPA_C).fit(base.rows, base.obs)
    m_free = SimModel("decay", seed=seed).fit(base.rows, base.obs)
    win = {}
    for k, m in (("fixed", m_fix), ("fitted", m_free)):
        w = effective_window(m.params_, ref)
        win[k] = dict(months=None if np.isnan(w.months) else round(float(w.months), 2),
                      censored=bool(w.censored), excess_at_zero=round(float(w.excess_at_zero), 3))
    if boot:
        bw = bootstrap_window(base.rows, base.obs, base.campaigns, ref, boot,
                              dict(kappa_c_fixed=KAPPA_C), seed)
        win["bootstrap"] = dict(n=boot, quantiles={str(q): round(float(v), 2) for q, v in (bw["quantiles"] or {}).items()},
                                **{k: v for k, v in bw.items() if k not in ("quantiles", "samples") and not hasattr(v, "__len__")})
    out["window"] = win
    out["reference"] = ref.__dict__
    out["observed"] = dict(broke=int(base.obs.broke.sum()), exploited=int(base.obs.exploited.sum()),
                           depth_median=round(float(np.median(base.obs.depth_km)), 2))
    return out


def check_base(report):
    """Scratch copy, gold-impute rows missing <= 2 pre fields and no outcome."""
    primary = load_cases(ROOT)
    feats = defaultdict(list)  # field -> [(date, value)]
    for c in primary:
        for f in NULLABLE_PRE:
            feats[f].append((c.date, getattr(c.pre, f).value))
    meta = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "data" / "meta").glob("*.json")}
    imputed, skipped = {}, {}
    tmp = Path(tempfile.mkdtemp(prefix="pl5-"))
    for d in ("data", "cache", "jobs"):
        shutil.copytree(ROOT / d, tmp / d)
    for cid, miss in report["incomplete"].items():
        pre = [m.split(" (")[0].split(".", 1)[1] for m in miss if m.startswith("pre.")]
        out = [m for m in miss if m.startswith("outcomes.")]
        if out or len(pre) > 2:
            skipped[cid] = miss
            continue
        from datetime import date
        on = date.fromisoformat(meta[cid]["date"])
        g_path = tmp / "data" / "gold" / f"{cid}.json"
        g = json.loads(g_path.read_text(encoding="utf-8")) if g_path.exists() else {}
        vals = {}
        for f in pre:
            earlier = [v for d, v in feats[f] if d < on]
            pool = earlier or [v for _, v in feats[f]]
            v = median(pool)
            v = int(round(v)) if f in INT_FIELDS else round(float(v), 2)
            vals[f] = dict(value=v, from_earlier=bool(earlier), n=len(pool))
            g.setdefault("pre", {})[f] = {
                "value": v, "quote": f"P21 check fit: median of {len(pool)} "
                                     f"{'earlier ' if earlier else ''}complete rows. Not data.",
                "source_id": "p21-imputed", "confidence": 0.2,
                "coder": {"kind": "human", "name": "p21-imputed (model input only)"}, "coded_at": NOW}
        g_path.write_text(json.dumps(g), encoding="utf-8")
        imputed[cid] = vals
    rep = assemble(tmp)
    cases = load_cases(tmp)
    shutil.rmtree(tmp, ignore_errors=True)
    return CaseBase.from_cases(cases), imputed, skipped, rep


def measures(report):
    st = JobStore(ROOT)
    low, tot = defaultdict(int), defaultdict(int)
    for kind in ("code_pre", "code_sector", "code_outcome"):
        for cid, outs in st.accepted_outputs(kind).items():
            for o in outs:
                for f, v in o["output"].items():
                    if f in ("missing_reasons",) or f.endswith("_range"):
                        continue
                    if kind == "code_sector" and v is None:
                        continue  # null = inherit (P8), not a codability failure
                    if f in P28_DROPPED:
                        continue
                    p29 = f in P29_FIELDS and o.get("prompt_version", "") >= P29_FROM[kind]
                    if p29 and v is None:
                        continue  # null with a reason, filled from map or gold (P29)
                    tot[f] += 1
                    if v is None or (isinstance(v, dict) and v.get("confidence", 1) <= 0.3):
                        low[f] += 1
    codability = {f: dict(low=low[f], n=tot[f], share=round(low[f] / tot[f], 2)) for f in sorted(tot)}
    sec = st.accepted_outputs("code_sector")
    supported = sum(any(v is not None for k, v in o[-1]["output"].items() if k != "missing_reasons")
                    for o in sec.values())
    gold = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "data" / "gold").glob("*.json")}
    clock = []
    for a, outs in st.accepted_outputs("code_pre").items():
        g = gold.get(a, {}).get("pre", {})
        for f in ("months_since_first_use", "series_position"):
            if f in g:
                ai = [o["output"].get(f) for o in outs]
                ai = [x["value"] for x in ai if isinstance(x, dict)]
                clock.append(dict(attack=a, field=f, gold=g[f]["value"], ai=ai))
    ann = json.loads((ROOT / "pilot" / "annotations.json").read_text(encoding="utf-8"))
    deliv = [v.get("delivery") for k, v in ann.items() if not k.startswith("_") and isinstance(v, dict)
             and v.get("delivery") is not None]
    leak = json.loads((ROOT / "out" / "pl4-leak.json").read_text(encoding="utf-8"))
    return dict(codability=codability,
                rejections=dict(accepted_jobs=st.status()["accepted"], rejected_now=st.status()["rejected"]),
                sector_support=dict(rows=len(sec), with_local_value=supported),
                clock=clock, delivery=dict(rows=len(deliv), failed=sum(d <= 1 for d in deliv),
                                           values=deliv),
                leakage=dict(attacks_named=leak["attacks_named"], attacks=leak["attacks"]),
                assembled=dict(written=len(report["written"]), incomplete=len(report["incomplete"])))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--boot", type=int, default=200)
    a = ap.parse_args()
    tmp = Path(tempfile.mkdtemp(prefix="pl5r-"))
    for d in ("data", "cache", "jobs"):
        shutil.copytree(ROOT / d, tmp / d)
    report = assemble(tmp)  # same as data/cases; on a copy so data/ is untouched
    shutil.rmtree(tmp, ignore_errors=True)
    res = dict(measures=measures(report))
    primary = CaseBase.from_cases(load_cases(ROOT))
    res["primary"] = fit_report(primary, a.boot)
    cb, imputed, skipped, rep = check_base(report)
    res["check"] = fit_report(cb, a.boot)
    res["check"].update(imputed=imputed, skipped=skipped, rows=cb.ids)
    res["primary"]["rows"] = primary.ids
    (ROOT / "out" / "pl5.json").write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    for k in ("primary", "check"):
        r = res[k]
        print(k, r["n"], "rows", r["campaigns"], "campaigns", r["kinds"], "window", r["window"])
        for name, v in r["cv"].items():
            print(f"   {name:28} {v['loss']:.3f} ±{v['se']:.3f}")


if __name__ == "__main__":
    main()
