"""Assemble Case records from accepted codings (HANDOFF T6).

Inputs, per case:
  cache/accepted/*.json     AI codings (code_pre, code_outcome), possibly
                            several per case (repeat coding)
  data/meta/<case_id>.json  human-entered: name, date, campaign_id, series_id,
                            kind, matched_to, fame, what_is_new, geometry
  data/gold/<case_id>.json  optional human codings: {"pre": {...}, "outcomes": {...}}
                            with Coded values whose coder.kind is "human"
                            (data/gold/<attack_id>.json applies to all its sectors)

Sector rows (meta has attack_id): pre-attack features come from the attack's
code_pre coding, shared by every sector; the local fields come from the
sector's code_sector coding when there is one.

Rules:
  - Invariant 7: a human (gold) value always wins over model values.
  - Several model codings: numbers and ordinals take the lower median, so the
    chosen value is a real coding with a real quote; categoricals and booleans
    take the mode (ties broken by confidence).
  - Disagreement (distinct values per field) is recorded in
    data/cases/_disagreements.json for the audit queue.

Output: data/cases/<case_id>.json, validated as schema.Case.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from pydantic import ValidationError

from .jobs import JobStore
from .schema import CONFIDENCE_FLOOR, LOCAL_FIELDS, Case, Outcomes, PreFeatures

PRE_FIELDS = list(PreFeatures.model_fields)
OUT_CODED = [f for f, info in Outcomes.model_fields.items()
             if "Coded" in str(info.annotation)]
OUT_PLAIN = [f for f in Outcomes.model_fields if f not in OUT_CODED]
META_FIELDS = ("name", "date", "campaign_id", "series_id", "attack_id", "sector",
               "kind", "matched_to", "fame", "what_is_new", "row_basis",
               "neighbour_of", "location",
               "front_before", "front_after")


def _choose(codings: list[dict]) -> tuple[dict, int]:
    """Pick one coding to stand for the field. Returns (coding, n_distinct)."""
    values = [c["value"] for c in codings]
    distinct = len({json.dumps(v, sort_keys=True) for v in values})
    if all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in values):
        ordered = sorted(codings, key=lambda c: (c["value"], -c["confidence"]))
        return ordered[(len(ordered) - 1) // 2], distinct
    counts = Counter(json.dumps(v, sort_keys=True) for v in values)
    top = max(counts.values())
    winners = [c for c in codings
               if counts[json.dumps(c["value"], sort_keys=True)] == top]
    return max(winners, key=lambda c: c["confidence"]), distinct


def _load(path: Path) -> dict | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def assemble(root: str | Path) -> dict:
    root = Path(root)
    store = JobStore(root)
    pre_codings = store.accepted_outputs("code_pre")
    sector_codings = store.accepted_outputs("code_sector")
    out_codings = store.accepted_outputs("code_outcome")
    meta_dir, gold_dir = root / "data" / "meta", root / "data" / "gold"
    cases_dir = root / "data" / "cases"
    cases_dir.mkdir(parents=True, exist_ok=True)

    ids = sorted({p.stem for p in meta_dir.glob("*.json")} if meta_dir.exists() else set())
    report = {"written": [], "incomplete": {}, "invalid": {}, "no_meta": [],
              "local_fallback": {}}
    attack_ids = set()
    for cid in ids:
        a = (_load(meta_dir / f"{cid}.json") or {}).get("attack_id")
        if a:
            attack_ids.add(a)
    report["no_meta"] = sorted((set(pre_codings) | set(out_codings) | set(sector_codings))
                               - set(ids) - attack_ids)
    disagreements = {}

    report["below_floor"] = {}

    def coded(codings, key, f):
        # P20: a numeric model value under the confidence floor counts as missing.
        out = []
        for c in codings.get(key, []):
            v = c["output"].get(f)
            if not isinstance(v, dict):
                continue
            num = isinstance(v["value"], (int, float)) and not isinstance(v["value"], bool)
            if num and v["confidence"] < CONFIDENCE_FLOOR:
                note = f"{f}={v['value']} @{v['confidence']}"
                seen = report["below_floor"].setdefault(key, [])
                if note not in seen:      # attack fields are read once per sector
                    seen.append(note)
                continue
            out.append(v)
        return out

    for cid in ids:
        meta = _load(meta_dir / f"{cid}.json")
        attack = meta.get("attack_id") or cid
        split = attack != cid
        gold = _load(gold_dir / f"{cid}.json") or {}
        gold_attack = (_load(gold_dir / f"{attack}.json") or {}) if split else {}
        for name, g in ((cid, gold), (attack, gold_attack)):
            for section in ("pre", "outcomes"):
                for field, v in g.get(section, {}).items():
                    if v.get("coder", {}).get("kind") != "human":
                        raise ValueError(f"gold {name}.{section}.{field} is not human-coded")

        built, missing, dis = {"pre": {}, "outcomes": {}}, [], {}

        # Pre-attack features. Precedence, highest first:
        #   gold for this row > sector coding (local fields of a sector row)
        #   > gold for the attack > attack coding.
        for f in PRE_FIELDS:
            if f in gold.get("pre", {}):
                built["pre"][f] = gold["pre"][f]
                continue
            if split and f in LOCAL_FIELDS:
                cands = coded(sector_codings, cid, f)
                if cands:
                    built["pre"][f], n = _choose(cands)
                    if n > 1:
                        dis[f] = n
                    continue
            if f in gold_attack.get("pre", {}):
                built["pre"][f] = gold_attack["pre"][f]
                continue
            cands = coded(pre_codings, attack, f)
            if not cands:
                missing.append(f"pre.{f}" + (f" (attack {attack})" if split else ""))
                continue
            built["pre"][f], n = _choose(cands)
            if n > 1:
                dis[f] = n
            if split and f in LOCAL_FIELDS:
                # No sector-level coding: the attack's value stands in. Logged,
                # because a whole-attack width is wrong for one sector.
                report["local_fallback"].setdefault(cid, []).append(f)

        # Outcomes are always per row.
        for f in OUT_CODED:
            if f in gold.get("outcomes", {}):
                built["outcomes"][f] = gold["outcomes"][f]
                continue
            cands = coded(out_codings, cid, f)
            if not cands:
                if f in ("depth_km", "exploited", "broke"):
                    missing.append(f"outcomes.{f}")
                continue
            built["outcomes"][f], n = _choose(cands)
            if n > 1:
                dis[f] = n
        # Plain outcome fields (ranges): gold first, else the first coding that has one.
        for f in OUT_PLAIN:
            if f in gold.get("outcomes", {}):
                built["outcomes"][f] = gold["outcomes"][f]
                continue
            for c in out_codings.get(cid, []):
                if c["output"].get(f) is not None:
                    built["outcomes"][f] = c["output"][f]
                    break

        if missing:
            report["incomplete"][cid] = missing
            continue
        record = {"case_id": cid, **{k: meta[k] for k in META_FIELDS if k in meta},
                  "pre": built["pre"], "outcomes": built["outcomes"]}
        try:
            case = Case.model_validate(record)
        except ValidationError as e:
            report["invalid"][cid] = [f"{'.'.join(map(str, x['loc']))}: {x['msg']}"
                                      for x in e.errors(include_url=False)][:5]
            continue
        (cases_dir / f"{cid}.json").write_text(case.model_dump_json(indent=2),
                                               encoding="utf-8")
        report["written"].append(cid)
        if dis:
            disagreements[cid] = dis

    # A row written by an earlier run but not by this one (now incomplete or
    # invalid, or its meta removed) must not stay behind for load_cases().
    report["removed"] = []
    for p in sorted(cases_dir.glob("*.json")):
        if not p.name.startswith("_") and p.stem not in report["written"]:
            p.unlink()
            report["removed"].append(p.stem)

    (cases_dir / "_disagreements.json").write_text(
        json.dumps(disagreements, indent=2, sort_keys=True), encoding="utf-8")
    return report


def load_cases(root: str | Path) -> list[Case]:
    d = Path(root) / "data" / "cases"
    return [Case.model_validate_json(p.read_text(encoding="utf-8"))
            for p in sorted(d.glob("*.json")) if not p.name.startswith("_")]
