"""File-based job store: the provider abstraction (ARCHITECTURE.md D1, D2).

The pipeline writes jobs to pending/, a worker (WORKER.md) writes results to
done/, and ingest() validates them into cache/accepted/ or moves them to
rejected/. Every operation is idempotent and safe to interrupt.

Workers return *drafts*: {value, quote, source_id, confidence} per field.
Ingest stamps coder and time; a worker cannot claim to be a human coder.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field, ValidationError, create_model

from .schema import (LOCAL_FIELDS, NULLABLE_OUT, NULLABLE_PRE, Coded, Job,
                     JobItem, JobKind, JobResult, Outcomes, PreFeatures,
                     compute_job_id)

T = TypeVar("T")


class Draft(BaseModel, Generic[T]):
    model_config = ConfigDict(extra="forbid")
    value: T
    quote: str = Field(min_length=1)
    source_id: str
    confidence: float = Field(ge=0.0, le=1.0)


def _draft_model(name: str, full: type[BaseModel],
                 only: tuple[str, ...] | None = None,
                 all_optional: bool = False,
                 nullable: tuple[str, ...] = ()) -> type[BaseModel]:
    """Mirror a model of Coded[X] fields as Draft[X] fields, so the worker's
    output schema can never drift from the stored schema. `only` restricts
    it to a subset of fields; `all_optional` lets every field be null;
    `nullable` fields must be present but may be null (P20), with the reason
    in `missing_reasons`."""
    fields = {}
    for fname, f in full.model_fields.items():
        if only is not None and fname not in only:
            continue
        ann = f.annotation
        meta = getattr(ann, "__pydantic_generic_metadata__", None)
        if meta and meta["origin"] is Coded:
            if all_optional:
                fields[fname] = (Draft[meta["args"][0]] | None, None)
            elif fname in nullable:
                fields[fname] = (Draft[meta["args"][0]] | None, ...)
            else:
                fields[fname] = (Draft[meta["args"][0]], ...)
        else:  # Optional[Coded[X]]
            inner = [a for a in getattr(ann, "__args__", ())
                     if getattr(a, "__pydantic_generic_metadata__", {}).get("origin") is Coded]
            if inner:
                arg = inner[0].__pydantic_generic_metadata__["args"][0]
                fields[fname] = (Draft[arg] | None, None)
            else:
                fields[fname] = (ann, f.default)
    if nullable or all_optional:
        fields["missing_reasons"] = (dict[str, str], {})
    return create_model(name, __config__=ConfigDict(extra="forbid"), **fields)


PreDraft = _draft_model("PreDraft", PreFeatures, nullable=NULLABLE_PRE)
# Null = nothing sector-specific in the passages; the row inherits (P8).
SectorDraft = _draft_model("SectorDraft", PreFeatures, LOCAL_FIELDS, all_optional=True)
OutcomeDraft = _draft_model("OutcomeDraft", Outcomes, nullable=NULLABLE_OUT)
# Kinds where a null needs a one-line reason (P20). Sector nulls mean "inherit".
REASON_REQUIRED = {"code_pre": NULLABLE_PRE, "code_outcome": NULLABLE_OUT}

# Kinds whose outputs are coded values. Free-text kinds are validated by the
# caller-supplied output_schema's required keys only.
DRAFT_MODELS: dict[str, type[BaseModel]] = {
    "code_pre": PreDraft,
    "code_sector": SectorDraft,
    "code_outcome": OutcomeDraft,
}


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def _atomic_write(path: Path, obj: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, sort_keys=True), encoding="utf-8")
    os.replace(tmp, path)


@dataclass
class IngestReport:
    job_id: str
    accepted: bool
    errors: list[str] = field(default_factory=list)
    model_mismatch: bool = False


class JobStore:
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)
        self.pending = self.root / "jobs" / "pending"
        self.done = self.root / "jobs" / "done"
        self.rejected = self.root / "jobs" / "rejected"
        self.accepted = self.root / "cache" / "accepted"
        for d in (self.pending, self.done, self.rejected, self.accepted):
            d.mkdir(parents=True, exist_ok=True)
        self._ids_path = self.root / "cache" / "item_ids.json"
        self._salt_path = self.root / "cache" / "item_salt.txt"

    # ---- anonymous item ids ----------------------------------------------
    # Case ids name the battle ("loos15-0925-d07"), so jobs carry an opaque
    # id instead: a salted hash, with the salt and the map kept in cache/,
    # which workers never read (WORKER.md). Ingest translates back, so
    # cache/accepted/ and everything downstream stay keyed by case id.

    def _id_map(self) -> dict[str, str]:
        if self._ids_path.exists():
            return json.loads(self._ids_path.read_text(encoding="utf-8"))
        return {}

    def opaque_id(self, case_id: str) -> str:
        if not self._salt_path.exists():
            import secrets
            self._salt_path.write_text(secrets.token_hex(16), encoding="utf-8")
        salt = self._salt_path.read_text(encoding="utf-8").strip()
        oid = "item-" + hashlib.sha256(f"{salt}:{case_id}".encode()).hexdigest()[:10]
        ids = self._id_map()
        if ids.get(oid) != case_id:
            ids[oid] = case_id
            _atomic_write(self._ids_path, ids)
        return oid

    def case_id(self, item_id: str) -> str:
        """Opaque id -> case id. Ids not in the map (jobs built before
        anonymous ids) are already case ids."""
        return self._id_map().get(item_id, item_id)

    # ---- build -----------------------------------------------------------

    def build(self, kind: JobKind, prompt_version: str, instructions: str,
              items: tuple[JobItem, ...], output_schema: dict | None = None
              ) -> tuple[Job, bool]:
        """Returns (job, written). written is False when the identical job is
        already pending or accepted (invariant 5)."""
        if output_schema is None:
            output_schema = DRAFT_MODELS[kind].model_json_schema()
        job_id = compute_job_id(kind, prompt_version, items)
        job = Job(job_id=job_id, kind=kind, prompt_version=prompt_version,
                  instructions=instructions, output_schema=output_schema,
                  items=items)  # the leakage barrier runs in this constructor
        if (self.accepted / f"{job_id}.json").exists() or \
           (self.pending / f"{job_id}.json").exists():
            return job, False
        _atomic_write(self.pending / f"{job_id}.json", job.model_dump(mode="json"))
        return job, True

    # ---- ingest ----------------------------------------------------------

    def ingest(self, expected_model: str | None = None) -> list[IngestReport]:
        reports = []
        for path in sorted(self.done.glob("*.json")):
            reports.append(self._ingest_one(path, expected_model))
        return reports

    def _ingest_one(self, path: Path, expected_model: str | None) -> IngestReport:
        job_id = path.stem
        rep = IngestReport(job_id=job_id, accepted=False)
        job_path = self.pending / f"{job_id}.json"
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            result = JobResult.model_validate(raw)
        except (ValueError, ValidationError) as e:
            rep.errors.append(f"unreadable result: {e}")
            return self._reject(path, rep)
        if result.job_id != job_id:
            rep.errors.append("job_id in file does not match filename")
            return self._reject(path, rep)
        if not job_path.exists():
            if (self.accepted / f"{job_id}.json").exists():
                path.unlink()            # duplicate of an accepted job
                rep.accepted = True
                return rep
            rep.errors.append("no pending job with this id")
            return self._reject(path, rep)

        job = Job.model_validate_json(job_path.read_text(encoding="utf-8"))
        stamped = self._validate(job, result, rep)
        if rep.errors:
            return self._reject(path, rep)   # job stays pending for a re-run

        rep.model_mismatch = bool(expected_model) and result.model != expected_model
        _atomic_write(self.accepted / f"{job_id}.json", {
            "job": job.model_dump(mode="json"),
            "model": result.model,
            "model_mismatch": rep.model_mismatch,
            "completed_at": result.completed_at.isoformat(),
            "outputs": {self.case_id(k): v for k, v in stamped.items()},
        })
        job_path.unlink()
        path.unlink()
        rep.accepted = True
        return rep

    def _validate(self, job: Job, result: JobResult, rep: IngestReport) -> dict:
        want = {it.item_id for it in job.items}
        got = set(result.outputs)
        if want != got:
            rep.errors.append(f"item ids differ: missing {sorted(want - got)}, "
                              f"unexpected {sorted(got - want)}")
            return {}
        draft_model = DRAFT_MODELS.get(job.kind)
        now = datetime.now(timezone.utc).isoformat()
        coder = {"kind": "model", "name": result.model,
                 "prompt_version": job.prompt_version}
        stamped: dict[str, dict] = {}
        for it in job.items:
            out = result.outputs[it.item_id]
            if draft_model is None:
                missing = [k for k in job.output_schema.get("required", []) if k not in out]
                if missing:
                    rep.errors.append(f"{it.item_id}: missing keys {missing}")
                stamped[it.item_id] = out
                continue
            try:
                draft = draft_model.model_validate(out)
            except ValidationError as e:
                rep.errors.append(f"{it.item_id}: {e.error_count()} schema errors: "
                                  f"{e.errors(include_url=False)[:3]}")
                continue
            for fname in REASON_REQUIRED.get(job.kind, ()):
                if getattr(draft, fname, None) is None and \
                        not draft.missing_reasons.get(fname, "").strip():
                    rep.errors.append(f"{it.item_id}.{fname}: null without a "
                                      f"missing_reason")
            texts = {}
            for p in it.passages:
                texts[p.source_id] = texts.get(p.source_id, "") + " " + _norm(p.text)
            item_out = {}
            for fname, val in draft:
                if not isinstance(val, Draft):
                    item_out[fname] = val
                    continue
                # Invariant 2: the quote must exist in the cited passage.
                if val.source_id not in texts:
                    rep.errors.append(f"{it.item_id}.{fname}: unknown source_id "
                                      f"{val.source_id!r}")
                elif _norm(val.quote) not in texts[val.source_id]:
                    rep.errors.append(f"{it.item_id}.{fname}: quote not found in "
                                      f"source {val.source_id!r}")
                d = val.model_dump(mode="json")
                d.update(coder=coder, coded_at=now)
                item_out[fname] = d
            stamped[it.item_id] = item_out
        return stamped

    def _reject(self, path: Path, rep: IngestReport) -> IngestReport:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        dest = self.rejected / f"{path.stem}.{stamp}.json"
        try:
            body = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            body = {"raw": path.read_text(encoding="utf-8", errors="replace")}
        _atomic_write(dest, {"errors": rep.errors, "result": body})
        path.unlink()
        return rep

    # ---- read ------------------------------------------------------------

    def status(self) -> dict[str, int]:
        return {name: len(list(d.glob("*.json"))) for name, d in
                (("pending", self.pending), ("done", self.done),
                 ("rejected", self.rejected), ("accepted", self.accepted))}

    def accepted_outputs(self, kind: JobKind) -> dict[str, list[dict]]:
        """item_id -> every accepted output for it (several if repeat-coded
        under different prompt versions or models)."""
        out: dict[str, list[dict]] = {}
        for path in sorted(self.accepted.glob("*.json")):
            rec = json.loads(path.read_text(encoding="utf-8"))
            if rec["job"]["kind"] != kind:
                continue
            for item_id, o in rec["outputs"].items():
                out.setdefault(item_id, []).append({
                    "model": rec["model"],
                    "prompt_version": rec["job"]["prompt_version"],
                    "output": o,
                })
        return out
