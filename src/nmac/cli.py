"""Command-line tool (HANDOFF T7). Run from the project root:

    python -m nmac.cli <command> ...

Commands
  example                write two fictional example cases to sources/ and data/meta/
  jobs build             build coding jobs from sources/ (--kind, --version, --batch)
  jobs status            count pending / done / rejected / accepted jobs
  jobs ingest            validate worker results in jobs/done/
  assemble               build data/cases/ from accepted codings, meta and gold
  eval                   compare all models by grouped cross-validation
  brief                  one-page staff brief for a case or a scenario
  recover                recovery-study sweep (slow; see recovery.py)
  sensitivity            sensitivity of the window to the fixed assumptions (slow)

Add --demo to eval or brief to use a synthetic case base instead of data/cases/.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path


def _base(args):
    from .casebase import CaseBase
    if args.demo:
        return CaseBase.demo(n=args.demo_n, seed=args.seed, sectors=args.demo_sectors)
    from .assemble import load_cases
    return CaseBase.from_cases(load_cases(args.root))


def cmd_example(args):
    from .examples import write_examples
    print(json.dumps(write_examples(args.root), indent=2))


def cmd_jobs(args):
    from .jobs import JobStore
    store = JobStore(args.root)
    if args.action == "build":
        from .sources import build_jobs
        print(json.dumps(build_jobs(args.root, args.kind, args.version, args.batch), indent=2))
    elif args.action == "status":
        print(json.dumps(store.status(), indent=2))
    else:
        reps = store.ingest(args.expected_model)
        ok = [r for r in reps if r.accepted]
        print(f"{len(ok)} accepted, {len(reps) - len(ok)} rejected")
        for r in reps:
            if r.model_mismatch:
                print(f"  {r.job_id}: accepted, but the model differs from --expected-model")
            for e in r.errors:
                print(f"  {r.job_id}: {e}")


def cmd_assemble(args):
    from .assemble import assemble
    print(json.dumps(assemble(args.root), indent=2))


def cmd_eval(args):
    import numpy as np
    from .embed import CaseSpace
    from .evaluate import by_fame, grouped_cv, novelty_auc
    from .models import BaseRate, SimModel
    from .models_stat import ForceRatioOnly, KNNModel, LogisticModel

    base = _base(args)
    kc = args.kappa_c
    models = {
        "Base rate": BaseRate,
        "Force ratio only": ForceRatioOnly,
        "Logistic": LogisticModel,
        "Nearest neighbours": KNNModel,
        f"Sim, countermeasures fixed {kc}": lambda: SimModel("decay", seed=args.seed,
                                                              kappa_c_fixed=kc),
        "Sim, countermeasures fitted": lambda: SimModel("decay", seed=args.seed),
    }
    tiers = sorted(set(base.fame.tolist()))
    head = ("| Model | Loss | SE | " + " | ".join(f"Fame {t}" for t in tiers) + " |")
    lines = [f"# Model comparison ({len(base)} cases, "
             f"{len(set(base.campaigns.tolist()))} campaigns"
             f"{', DEMO DATA' if base.synthetic else ''})", "",
             "Leave-campaigns-out cross-validation. Loss = Brier(broke) + "
             "Brier(exploited) + squared error of log depth; lower is better.", "",
             head, "|" + " --- |" * (3 + len(tiers))]
    for name, make in models.items():
        print(f"  fitting {name} ...", file=sys.stderr)
        r = grouped_cv(make, base.rows, base.obs, base.campaigns)
        fame = by_fame(r.case_loss, base.fame)
        lines.append(f"| {name} | {r.loss:.3f} | {r.se:.3f} | "
                     + " | ".join(f"{fame[t]['loss']:.3f}" for t in tiers) + " |")
    cs = CaseSpace().fit(base.rows, base.dates)
    first = np.array([r["method"] != "none" and r["months_since_first_use"] == 0
                      for r in base.rows])
    lines += ["", f"Novelty score ranks first uses above other cases with AUC "
              f"{novelty_auc(cs.base_novelty_, first):.2f} (0.5 = chance)."]
    _emit("\n".join(lines) + "\n", args.out)


def cmd_brief(args):
    from .brief import Query, build_brief
    base = _base(args)
    if args.scenario:
        from .schema import Scenario
        s = Scenario.model_validate_json(Path(args.scenario).read_text(encoding="utf-8"))
        q = Query(f"Scenario {s.scenario_id}", s.date, s.to_features())
    else:
        case_id = args.case
        if case_id is None:
            case_id = _default_demo_case(base) if args.demo else None
        if case_id is None:
            sys.exit("give --case ID or --scenario FILE")
        i = base.index(case_id)
        q = Query(base.names[i], base.dates[i], base.rows[i],
                  dict(depth_km=float(base.obs.depth_km[i]), broke=bool(base.obs.broke[i]),
                       exploited=bool(base.obs.exploited[i])))
        base = base.without(i)
    _emit(build_brief(q, base, args.kappa_c, args.bootstrap, args.seed), args.out)


def _default_demo_case(base) -> str:
    for i, r in enumerate(base.rows):
        if i > len(base) // 3 and r["method"] != "none" and r["months_since_first_use"] == 0:
            return base.ids[i]
    return base.ids[-1]


def cmd_recover(args):
    from .recovery import VARIANTS, sweep
    sweep(args.ns, VARIANTS, args.p_flips, args.trials, args.out_dir)


def cmd_sensitivity(args):
    from .sensitivity import run
    run(args.out_dir, n_cases=args.n, seed=args.seed)


def _emit(text: str, out: str | None):
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(text, encoding="utf-8")
        print(f"wrote {out}")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(text)


def main(argv=None):
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    ap = argparse.ArgumentParser(prog="nmac", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".", help="project root (default: current folder)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("example").set_defaults(fn=cmd_example)

    j = sub.add_parser("jobs")
    j.add_argument("action", choices=("build", "status", "ingest"))
    j.add_argument("--kind", default="code_pre",
                   choices=("code_pre", "code_sector", "code_outcome"))
    j.add_argument("--version", default="v1")
    j.add_argument("--batch", type=int, default=10)
    j.add_argument("--expected-model", default=None)
    j.set_defaults(fn=cmd_jobs)

    sub.add_parser("assemble").set_defaults(fn=cmd_assemble)

    for name, fn in (("eval", cmd_eval), ("brief", cmd_brief)):
        p = sub.add_parser(name)
        p.add_argument("--demo", action="store_true", help="use a synthetic case base")
        p.add_argument("--demo-n", type=int, default=120)
        p.add_argument("--demo-sectors", type=int, default=1,
                       help="split each demo attack into this many sector rows")
        p.add_argument("--seed", type=int, default=0)
        p.add_argument("--kappa-c", type=float, default=0.5,
                       help="fixed countermeasure erosion (D9)")
        p.add_argument("--out", default=None, help="write markdown here")
        p.set_defaults(fn=fn)
        if name == "brief":
            p.add_argument("--case", default=None)
            p.add_argument("--scenario", default=None, help="Scenario JSON file")
            p.add_argument("--bootstrap", type=int, default=0,
                           help="campaign resamples for the window range (try 100)")

    r = sub.add_parser("recover")
    r.add_argument("--ns", type=int, nargs="+", default=[30, 60, 100, 200, 400])
    r.add_argument("--p-flips", type=float, nargs="+", default=[0.0, 0.15, 0.30])
    r.add_argument("--trials", type=int, default=30)
    r.add_argument("--out-dir", default="out")
    r.set_defaults(fn=cmd_recover)

    s = sub.add_parser("sensitivity")
    s.add_argument("--n", type=int, default=200)
    s.add_argument("--seed", type=int, default=0)
    s.add_argument("--out-dir", default="out")
    s.set_defaults(fn=cmd_sensitivity)

    args = ap.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
