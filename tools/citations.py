"""One citation style for the whole site: (Edmonds 1928, pp. 151–159).

Works are listed once, on out/sources.html. Page numbers come from the source_id lines of the passage files,
never from memory.
"""
from __future__ import annotations

import re

# volume prefix -> (short form, full entry, archive.org identifier)
BOOKS = {
    "boh-i": ("Edmonds and Wynne 1927",
              "J. E. Edmonds and G. C. Wynne, <cite>Military Operations, France and Belgium, 1915</cite>, vol. I (1927).",
              "in.ernet.dli.2015.210675"),
    "boh-ii": ("Edmonds 1928",
               "J. E. Edmonds, <cite>Military Operations, France and Belgium, 1915</cite>, vol. II (1928).",
               "in.ernet.dli.2015.210676"),
    "boh-iii": ("Edmonds 1932",
                "J. E. Edmonds, <cite>Military Operations, France and Belgium, 1916</cite>, vol. I (1932).",
                "in.ernet.dli.2015.210679"),
}
SOURCE_ID = re.compile(r"boh-(iii|ii|i)-p(\d+)(?:-p?(\d+))?")


def pages(first: int, last: int | None = None) -> str:
    return f"p. {first}" if last is None or last == first else f"pp. {first}–{last}"


def cite(source_id: str) -> str:
    """'boh-ii-p151-159' -> 'Edmonds 1928, pp. 151–159'. Unknown ids come back unchanged."""
    m = SOURCE_ID.fullmatch(source_id.strip())
    if not m:
        return source_id
    return f"{BOOKS['boh-' + m[1]][0]}, {pages(int(m[2]), int(m[3]) if m[3] else None)}"


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]

# How the raw record codes are shown to readers (the records themselves keep the codes).
LABELS = {
    "map-p22 (traced by Claude, checked by eye)": "map measurement: traced by an AI model, checked by eye",
    "text-p22d (read by Claude from the row's geography passage)": "read from the geography passage by an AI model",
}


def display(text: str) -> str:
    """Reader-facing form of text built from the records: house citations, plain labels, no internal paths."""
    for code, label in LABELS.items():
        text = text.replace(code, label)
    text = re.sub(r"map-p22 \(traced by Claude, checked by eye(;[^)]*)?\)",
                  lambda m: "map measurement: traced by an AI model, checked by eye" + (m[1] or ""), text)
    text = text.replace("; applied on the user's decision", "; adopted after review")
    text = re.sub(r"BOH 1915 vol\. II,? (?=Sketch)", "Edmonds 1928, ", text)
    text = re.sub(r"BOH 1915 vol\. I,? (?=Sketch)", "Edmonds and Wynne 1927, ", text)
    text = re.sub(r"boh-(iii|ii|i) sketch (\w+)", lambda m: f"{BOOKS['boh-' + m[1]][0]}, Sketch {m[2]}", text)
    text = re.sub(r" PILOT\.md P22, user decision (\d{4})-(\d\d)-(\d\d)\.",
                  lambda m: f" Adopted after review, {int(m[3])} {MONTHS[int(m[2]) - 1]} {m[1]}.", text)
    text = text.replace(" PILOT.md P22.", "").replace(" (source geography)", "")
    text = re.sub(r" \(geo/work/[\w.\-]+\)", "", text)
    return SOURCE_ID.sub(lambda m: cite(m[0]), text)


def merged(spans) -> list[tuple[int, int]]:
    out: list[list[int]] = []
    for a, b in sorted(spans):
        if out and a <= out[-1][1] + 1:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [(a, b) for a, b in out]
