"""P30: find and draft source passages from the OCR text already on disk.

  python tools/find_passages.py find  --vol ii "Hooge" "liquid fire"
  python tools/find_passages.py show  --vol ii 100 101
  python tools/find_passages.py draft --vol ii 100 101 sources/<case>/outcome/01.md
  python tools/find_passages.py time  <case_id> start|stop     (effort log)

find   ranks printed pages by how many of the terms they contain (all terms
       must appear within the page or its neighbour). Index and contents
       pages are skipped.
draft  writes `source_id: boh-<vol>-p<a>-<b>` and the pages' text, with
       line-end hyphens joined and footnotes kept, for a person to trim.
       It never overwrites an existing file.
time   appends to pilot/effort.json so effort per row is measured (P30).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VOLS = {"i": "pilot/raw/boh-1915-1/text.txt", "ii": "pilot/raw/boh-1915-2.txt",
        "iii": "pilot/raw/boh-1916-1/text.txt"}
# Page numbers: a bare line ("101", OCR'd "S26", "lOl") or a running head
# ("102 JUNE-SEPTEMBER"). OCR swaps some digits, so each candidate has several
# readings; the page sequence is the longest chain rising by 1-4 per step.
_NUM = r"[0-9lIiOoSB]{1,3}"
_CAND = re.compile(rf"^\s*(?:({_NUM})(?:\s+[A-Z][A-Z .,'’&-]{{3,}})?|[A-Z][A-Z .,'’&-]{{3,}}?\s+({_NUM}))\s*$")
_SUBS = {"l": "1", "I": "1", "i": "1", "O": "0", "o": "0", "S": "35", "B": "83", "8": "83"}


def _readings(tok: str) -> set[int]:
    outs = {""}
    for ch in tok:
        opts = _SUBS.get(ch, ch)
        outs = {o + c for o in outs for c in opts}
    return {int(o) for o in outs if o.isdigit() and int(o) > 0}


def pages(vol: str) -> dict[int, str]:
    lines = (ROOT / VOLS[vol]).read_text(encoding="utf-8", errors="replace").splitlines()
    cands = []  # (line index, reading)
    for i, ln in enumerate(lines):
        m = _CAND.match(ln)
        if m and not re.fullmatch(r"\s*[A-Za-z]+\s*", ln):
            cands += [(i, n) for n in _readings(m.group(1) or m.group(2))]
    best, prev = [1] * len(cands), [-1] * len(cands)
    for j in range(len(cands)):
        for k in range(max(0, j - 80), j):
            if cands[k][0] < cands[j][0] and 1 <= cands[j][1] - cands[k][1] <= 4 \
                    and best[k] + 1 > best[j]:
                best[j], prev[j] = best[k] + 1, k
    j = max(range(len(cands)), key=best.__getitem__) if cands else -1
    marks = []
    while j >= 0:
        marks.append(cands[j]); j = prev[j]
    marks.reverse()
    out = {}
    for (i, n), nxt in zip(marks, marks[1:] + [(len(lines), None)]):
        out[n] = "\n".join(lines[i + 1:nxt[0]])   # text after page n's number
    return out


def clean(text: str) -> str:
    text = re.sub(r"-\s*\n\s*", "", text)          # join line-end hyphens
    text = re.sub(r"[ \t]+", " ", text)
    paras = [re.sub(r"\s*\n\s*", " ", p).strip() for p in re.split(r"\n\s*\n", text)]
    return "\n\n".join(p for p in paras if p)


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"-\s*\n\s*", "", s)).lower()


def find(vol, terms, top=15):
    pg = pages(vol)
    nums = sorted(pg)
    typical = sorted(len(v) for v in pg.values())[len(pg) // 2]
    hits = []
    for n in nums:
        here = (pg[n] + "\n" + pg.get(n + 1, "")).lower()
        if "index" in pg[n][:200].lower() or len(pg[n]) > 4 * typical:
            continue  # index, or the unparsed tail of the book
        if all(t.lower() in here for t in terms):
            score = sum(_norm(pg[n]).count(t.lower()) for t in terms)
            hits.append((score, n))
    for score, n in sorted(hits, reverse=True)[:top]:
        first = clean(pg[n])[:140].replace("\n", " ")
        print(f"p{n:>3}  score {score:>2}  {first}")
    if not hits:
        print("no page has all terms")


def draft(vol, a, b, path):
    p = ROOT / path
    if p.exists():
        sys.exit(f"{p} exists; not overwritten")
    pg = pages(vol)
    text = "\n\n".join(clean(pg[n]) for n in range(a, b + 1) if n in pg)
    p.parent.mkdir(parents=True, exist_ok=True)
    sid = f"boh-{vol}-p{a}" + (f"-{b}" if b != a else "")
    p.write_text(f"source_id: {sid}\n\n{text}\n", encoding="utf-8")
    print(f"wrote {p.relative_to(ROOT)} ({len(text.split())} words): trim it to what the row needs")


def timelog(case, what):
    f = ROOT / "pilot" / "effort.json"
    log = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    log.setdefault(case, []).append([what, datetime.now(timezone.utc).isoformat(timespec="seconds")])
    f.write_text(json.dumps(log, indent=1), encoding="utf-8")
    ev = log[case]
    mins = sum((datetime.fromisoformat(e[1]) - datetime.fromisoformat(s[1])).total_seconds() / 60
               for s, e in zip(ev[::2], ev[1::2]) if s[0] == "start" and e[0] == "stop")
    print(f"{case}: {mins:.0f} min logged")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("find"); f.add_argument("--vol", required=True, choices=VOLS); f.add_argument("terms", nargs="+")
    s = sub.add_parser("show"); s.add_argument("--vol", required=True, choices=VOLS); s.add_argument("a", type=int); s.add_argument("b", type=int)
    d = sub.add_parser("draft"); d.add_argument("--vol", required=True, choices=VOLS); d.add_argument("a", type=int); d.add_argument("b", type=int); d.add_argument("path")
    t = sub.add_parser("time"); t.add_argument("case"); t.add_argument("what", choices=["start", "stop"])
    a = ap.parse_args()
    if a.cmd == "find":
        find(a.vol, a.terms)
    elif a.cmd == "show":
        pg = pages(a.vol)
        for n in range(a.a, a.b + 1):
            print(f"===== p{n}\n{clean(pg.get(n, '(page not found)'))}")
    elif a.cmd == "draft":
        draft(a.vol, a.a, a.b, a.path)
    else:
        timelog(a.case, a.what)


if __name__ == "__main__":
    main()
