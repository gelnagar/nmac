"""Data contracts. See ARCHITECTURE.md sections 2 and 7.

Everything that crosses a boundary (disk, AI worker, future map client) is one
of these models. Keep this module free of logic beyond validation.
"""
from __future__ import annotations

import hashlib
import json
from datetime import date, datetime
from enum import Enum
from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, model_validator

SCHEMA_VERSION = "1"

T = TypeVar("T")


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# --------------------------------------------------------------------------
# Provenance
# --------------------------------------------------------------------------

class Coder(Strict):
    """Who produced a value. `kind='human'` values are never overwritten by AI."""
    kind: Literal["human", "model", "structured"]  # structured = Wikidata etc.
    name: str                       # person id, model id, or dataset name
    prompt_version: str | None = None


class Coded(Strict, Generic[T]):
    """A value plus the evidence for it. Invariant 2: `quote` must be a
    substring of a passage in the job that produced it (checked at ingest)."""
    value: T
    quote: str = Field(min_length=1)
    source_id: str
    confidence: float = Field(ge=0.0, le=1.0)
    coder: Coder
    coded_at: datetime


Ordinal = Literal[0, 1, 2, 3]


class Method(str, Enum):
    chemical = "chemical"
    armor = "armor"
    barrage = "barrage"          # novel artillery technique
    mine = "mine"
    flame = "flame"              # flame projectors (P27)
    infiltration = "infiltration"
    other = "other"
    none = "none"                # controls


class Terrain(str, Enum):
    open = "open"
    broken = "broken"            # woods, villages, ridges
    waterlogged = "waterlogged"
    fortified = "fortified"


# --------------------------------------------------------------------------
# Features and outcomes. Kept as two models so the leakage barrier (D3) is a
# type-level fact: a `code_pre` job's output schema is PreFeatures, full stop.
# --------------------------------------------------------------------------

class PreFeatures(Strict):
    """What was true before the attack. The 12 Stage-1 features."""
    method: Coded[Method]
    months_since_first_use: Coded[float]        # by anyone; 0 for a first use
    warning: Coded[Ordinal]                     # 0 none .. 3 specific and believed
    countermeasures: Coded[Ordinal]             # 0 none .. 3 issued and trained
    defender_experience: Coded[Ordinal]         # 0 never faced it .. 3 routine
    force_ratio: Coded[float]                   # attacker / defender, estimate
    front_width_km: Coded[float]
    terrain: Coded[Terrain]
    reserves_in_reach: Coded[Ordinal]           # 0 none .. 3 massed for exploitation
    objective_depth_km: Coded[float]
    series_position: Coded[int]                 # 1 = first use in this campaign
    source_quality: Coded[Literal[1, 2, 3]]


class Outcomes(Strict):
    depth_km: Coded[float]
    depth_km_range: tuple[float, float | None] | None = None   # P23: [n, None] = minimum only
    exploited: Coded[bool]                      # advanced through the defended zone
    broke: Coded[bool]                          # defender line broke
    casualty_ratio: Coded[float] | None = None  # attacker / defender
    casualty_ratio_range: tuple[float, float] | None = None


class GeoFeature(Strict):
    """GeoJSON Feature, WGS84 lon/lat. Stored now for the future map client."""
    type: Literal["Feature"] = "Feature"
    geometry: dict
    properties: dict = Field(default_factory=dict)


class Case(Strict):
    schema_version: str = SCHEMA_VERSION
    case_id: str
    name: str
    date: date
    campaign_id: str                 # CV group (D4)
    series_id: str | None = None     # repeated uses of one method in a campaign
    # Sector rows (D9). One attack split into several rows: they share
    # attack_id, and their pre-attack features are coded once for the attack
    # (only LOCAL_FIELDS are coded per sector). None = an unsplit attack.
    attack_id: str | None = None
    sector: str | None = None
    kind: Literal["novel", "control"]
    matched_to: str | None = None    # for controls: the novel case_id
    # P16: rows drawn from the attacker's orders or the defender's dispositions.
    row_basis: Literal["attacker", "defender"] = "attacker"
    # P17: a control that attacked the same day beside a novel attack.
    neighbour_of: str | None = None
    fame: Literal[1, 2, 3]           # human-entered (D7)
    pre: PreFeatures
    outcomes: Outcomes
    what_is_new: str = ""            # free text, unused by Stage-1 models
    location: GeoFeature | None = None
    front_before: GeoFeature | None = None
    front_after: GeoFeature | None = None

    @property
    def attack(self) -> str:
        """The attack this row belongs to (itself, if unsplit)."""
        return self.attack_id or self.case_id

    @model_validator(mode="after")
    def _control_rules(self) -> "Case":
        if (self.attack_id is None) != (self.sector is None):
            raise ValueError("attack_id and sector are set together, or neither")
        if self.kind == "control" and self.pre.method.value is not Method.none:
            raise ValueError("control cases must have method 'none'")
        if self.kind == "novel" and self.pre.method.value is Method.none:
            raise ValueError("novel cases need a method")
        if self.neighbour_of is not None and self.kind != "control":
            raise ValueError("neighbour_of is only for control rows (P17)")
        return self


# --------------------------------------------------------------------------
# Scenario: a drawn plan. Same downstream object as a Case (D6).
# --------------------------------------------------------------------------

class Axis(Strict):
    """One arrow on the future map."""
    geometry: GeoFeature             # LineString from start line to objective
    width_km: float = Field(gt=0)
    objective_depth_km: float = Field(gt=0)


class Scenario(Strict):
    schema_version: str = SCHEMA_VERSION
    scenario_id: str
    date: date
    axis: Axis
    method: Method
    months_since_first_use: float = Field(ge=0)
    warning: Ordinal
    countermeasures: Ordinal
    defender_experience: Ordinal
    force_ratio: float = Field(gt=0)
    terrain: Terrain
    reserves_in_reach: Ordinal
    series_position: int = Field(ge=1)

    def to_features(self) -> dict:
        """Plain feature dict in the same vocabulary as PreFeatures values.
        `embed` and `models` consume this shape for cases and scenarios alike
        (see `case_features`)."""
        return {
            "method": self.method.value,
            "months_since_first_use": self.months_since_first_use,
            "warning": self.warning,
            "countermeasures": self.countermeasures,
            "defender_experience": self.defender_experience,
            "force_ratio": self.force_ratio,
            "front_width_km": self.axis.width_km,
            "terrain": self.terrain.value,
            "reserves_in_reach": self.reserves_in_reach,
            "objective_depth_km": self.axis.objective_depth_km,
            "series_position": self.series_position,
        }


def case_features(case: Case) -> dict:
    """Case -> the same plain dict Scenario.to_features() returns.
    source_quality is deliberately excluded: it describes the record, not the
    battle, and is used only for weighting and missing-failure sensitivity."""
    p = case.pre
    out = {}
    for k in ("method", "months_since_first_use", "warning", "countermeasures",
              "defender_experience", "force_ratio", "front_width_km", "terrain",
              "reserves_in_reach", "objective_depth_km", "series_position"):
        v = getattr(p, k).value
        out[k] = v.value if isinstance(v, Enum) else v
    return out


# --------------------------------------------------------------------------
# Jobs (D1, D2)
# --------------------------------------------------------------------------

JobKind = Literal["code_pre", "code_sector", "code_outcome", "critique",
                  "explain_analogues"]

# Pre-attack features that differ between sectors of one attack. Everything
# else in PreFeatures is shared by the attack and coded once.
# Fields a sector row may code for itself (PILOT.md P8). Each is optional in a
# sector coding: null means "nothing sector-specific", and the row inherits
# the attack-level value (assemble logs it under local_fallback).
LOCAL_FIELDS = ("force_ratio", "front_width_km", "objective_depth_km",
                "warning", "countermeasures", "defender_experience")
PRE_ONLY_KINDS = ("code_pre", "code_sector")

# PILOT.md P20. Numeric fields a coder may return as null (with a
# missing_reason) when the passages give no basis. Categorical fields
# (method, terrain, source_quality, exploited, broke) always get a value.
NULLABLE_PRE = ("months_since_first_use", "warning", "countermeasures",
                "defender_experience", "force_ratio", "front_width_km",
                "reserves_in_reach", "objective_depth_km", "series_position")
NULLABLE_OUT = ("depth_km",)
# Numeric model codings below this confidence are treated as missing.
CONFIDENCE_FLOOR = 0.2


class Passage(Strict):
    source_id: str
    tag: Literal["pre", "outcome"]
    masked: bool
    text: str


class JobItem(Strict):
    item_id: str                     # opaque to the worker; maps back to a case
    passages: tuple[Passage, ...]


class Job(Strict):
    schema_version: str = SCHEMA_VERSION
    job_id: str
    kind: JobKind
    prompt_version: str
    instructions: str
    output_schema: dict              # JSON Schema the worker's output must satisfy
    items: tuple[JobItem, ...]

    @model_validator(mode="after")
    def _leakage_barrier(self) -> "Job":
        # Invariant 1. Structural, so no prompt can undo it.
        if self.kind in PRE_ONLY_KINDS:
            for it in self.items:
                for p in it.passages:
                    if p.tag != "pre" or not p.masked:
                        raise ValueError(
                            f"{self.kind} job may only carry masked 'pre' passages "
                            f"(item {it.item_id}, source {p.source_id})")
        return self


class JobResult(Strict):
    job_id: str
    model: str                       # exact model id the worker ran as
    completed_at: datetime
    outputs: dict[str, dict]         # item_id -> object matching output_schema


def compute_job_id(kind: str, prompt_version: str, items: tuple[JobItem, ...]) -> str:
    """Content hash (D2). Deterministic across machines and runs."""
    payload = {
        "schema_version": SCHEMA_VERSION,
        "kind": kind,
        "prompt_version": prompt_version,
        "items": [it.model_dump(mode="json") for it in items],
    }
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(blob.encode("ascii")).hexdigest()[:24]
