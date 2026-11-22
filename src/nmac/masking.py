"""Mask names, places and dates in pre-attack passages (HANDOFF T4, D3).

Names come from a human-written list per case (no automatic entity
recognition): each line of sources/<case_id>/names.txt is `KIND: name`, with
KIND one of UNIT, PLACE, PERSON (anything else is used as given). Variants of
one name go on one line separated by `|` (`UNIT: 47th Division | the 47th`)
and share a token; the first is the canonical name. Dates are
masked by pattern. Relative time ("three weeks later") is kept, because the
coder needs it.

Tokens are stable within one item: sources.load_passages shares one token
map across all of an item's passages, so the same name always becomes the
same token and the passages read coherently together.
"""
from __future__ import annotations

import re
from pathlib import Path

_MONTHS = ("January|February|March|April|May|June|July|August|September|"
           "October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|"
           "Oct|Nov|Dec")
_DAY = r"\d{1,2}(?:st|nd|rd|th)?"
_YEAR = r"(?:1[6-9]|20)\d{2}"
_DATE_PATTERNS = [
    # 22 April 1915, 22nd April, April 22, 1915, April 22
    rf"\b{_DAY}\s+(?:of\s+)?(?:{_MONTHS})\.?(?:,?\s+{_YEAR})?\b",
    rf"\b(?:{_MONTHS})\.?\s+{_DAY}(?:,?\s+{_YEAR})?\b",
    rf"\b(?:{_MONTHS})\.?\s+{_YEAR}\b",
    # 22/4/1915, 1915-04-22
    r"\b\d{1,2}[/.]\d{1,2}[/.](?:1[6-9]|20)\d{2}\b",
    r"\b(?:1[6-9]|20)\d{2}-\d{2}-\d{2}\b",
    rf"\b{_YEAR}\b",
]


# Ordinals left after the names list: unit numbers the list missed ("the 25th",
# "80th-85th Brigades") and days of the month ("night of the 23rd-24th"). Both
# let a reader place the battle (PL4). Kept when they describe a defence or a
# plan ("2nd line", "1st objective"), which the coder needs.
_ORDINAL = re.compile(
    r"\b\d{1,3}(?:st|nd|rd|th)\b(?!\s+(?:line|lines|position|positions|objective|"
    r"objectives|phase|phases|wave|waves|echelon|stage|stages|trench|trenches)\b)",
    re.IGNORECASE)


def read_names(path: str | Path) -> list[tuple[str, str]]:
    p = Path(path)
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        kind, sep, name = line.partition(":")
        if not sep or not name.strip():
            raise ValueError(f"{p}: expected 'KIND: name', got {line!r}")
        out.append((kind.strip().upper(), name.strip()))
    return out


def mask(text: str, names: list[tuple[str, str]], state: dict | None = None) -> str:
    """Pass the same `state` dict for every passage of one job item, so a name
    gets the same token in all of them (PLACE_5 must not mean two places)."""
    state = {} if state is None else state
    tokens: dict[str, str] = state.setdefault("tokens", {})
    counts: dict[str, int] = state.setdefault("counts", {})

    def token_for(kind: str, key: str) -> str:
        key = key.lower()
        if key not in tokens:
            counts[kind] = counts.get(kind, 0) + 1
            tokens[key] = f"{kind}_{counts[kind]}"
        return tokens[key]

    # Dates first, so a short name variant ("15th") cannot eat part of a date
    # ("15th September").
    for pat in _DATE_PATTERNS:
        text = re.sub(pat, lambda m: token_for("DATE", m.group(0)), text,
                      flags=re.IGNORECASE)

    # Expand `a | b` variants, all keyed to the canonical (first) name.
    variants = []
    for kind, name in names:
        parts = [p.strip() for p in name.split("|") if p.strip()]
        variants += [(kind, p, parts[0]) for p in parts]
    # Longest names first, so "Second Army" is masked before "Army".
    for kind, name, canon in sorted(variants, key=lambda v: -len(v[1])):
        pat = re.compile(rf"(?<!\w){re.escape(name)}s?(?!\w)", re.IGNORECASE)
        text = pat.sub(lambda m, k=kind, c=canon: token_for(k, c), text)
    # Last, so listed names ("25th Brigade" -> BRIGADE_1) keep their echelon.
    text = _ORDINAL.sub(lambda m: token_for("NUM", m.group(0)), text)
    return text
