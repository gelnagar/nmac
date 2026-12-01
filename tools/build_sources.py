"""Write out/sources.html: the works cited, and the printed pages each attack's passages come from.

  python tools/build_sources.py
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from citations import BOOKS, merged, pages  # noqa: E402


def attack_of(folder: str) -> str:
    return "-".join(folder.split("-")[:2])


def collect():
    spans = defaultdict(set)
    for f in ROOT.glob("sources/*/*/*.md"):
        folder = f.relative_to(ROOT / "sources").parts[0]
        for m in re.finditer(r"^source_id:\s*boh-(iii|ii|i)-p(\d+)(?:-p?(\d+))?", f.read_text(encoding="utf-8"), re.M):
            spans[(attack_of(folder), "boh-" + m[1])].add((int(m[2]), int(m[3] or m[2])))
    return spans


def attack_labels():
    labels = {}
    for f in sorted((ROOT / "data" / "meta").glob("*.json")):
        m = json.loads(f.read_text(encoding="utf-8"))
        key = attack_of(f.stem)
        d = date.fromisoformat(m["date"])
        place = re.sub(r"\s+\d{1,2}\s+[A-Z][a-z]+(\s+\d{4})?$", "", m["name"].split(",")[0])  # "Festubert 15 May" -> "Festubert"
        labels.setdefault(key, (d, f"{place}, {d.day} {d:%B %Y}"))
    return labels


def main():
    spans, labels = collect(), attack_labels()
    maps = {p.name[:-9]: p.name for p in (ROOT / "out").glob("*-map.html") if p.name != "nmac-map.html"}
    for key, page in maps.items():  # prefer the map's own title
        s = (ROOT / "out" / page).read_text(encoding="utf-8")
        title = re.search(r'"title":"((?:[^"\\]|\\.)*)"', s)
        if title and key in labels:
            labels[key] = (labels[key][0], json.loads(f'"{title[1]}"'))
    rows = []
    for key in sorted({k for k, _ in spans}, key=lambda k: labels.get(k, (date.max, k))[0]):
        refs = []
        for book, (short, _, _) in BOOKS.items():
            if (key, book) in spans:
                refs.append(f'<a href="#{book}">{short}</a>, ' +
                            "; ".join(pages(a, b) for a, b in merged(spans[(key, book)])))
        link = f'<a href="{maps[key]}">map</a>' if key in maps else ""
        rows.append(f'<tr id="{key}"><td>{labels.get(key, (None, key))[1]}</td><td>{"<br>".join(refs)}</td>'
                    f"<td>{link}</td></tr>")
    works = "".join(
        f'<li id="{key}"><b>{short}.</b> {full} <a href="https://archive.org/details/{ident}">Scan at archive.org</a>.</li>'
        for key, (short, full, ident) in BOOKS.items())
    works += ('<li id="lanchester"><b>Lanchester 1916.</b> F. W. Lanchester, <cite>Aircraft in Warfare: The Dawn of '
              "the Fourth Arm</cite> (London: Constable, 1916). Source of the square law used in the combat model.</li>")
    home = (ROOT / "out" / "index.html").read_text(encoding="utf-8")
    style = home[home.index("<style>"):home.index("</style>") + 8]
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NMAC Sources</title>
{style}
<style>table{{border-collapse:collapse;width:100%;font-size:14.5px}}th,td{{text-align:left;vertical-align:top;padding:8px 10px;border-bottom:1px solid var(--rule)}}.tw{{overflow-x:auto}}:target{{background:var(--warnbg)}}ul.works{{list-style:none;padding:0}}</style>
<link rel="stylesheet" href="theme.css">
</head>
<body>
<main>
<header>
  <div class="eyebrow">NMAC · Sources</div>
  <h1>Sources and page references</h1>
  <p>Pages cite works by author and year, for example (Edmonds 1928, pp. 151–159). Page numbers are printed page numbers. The three official histories are UK Crown publications whose copyright has expired.</p>
</header>
<section>
  <h2>Works cited</h2>
  <ul class="works">{works}</ul>
</section>
<section id="limits">
  <h2>Limits of the source</h2>
  <ul>
    <li><strong>One national account.</strong> Every record rests on the British official history, written by the army's own historical section from its war diaries in 1927–32. It is treated here as a source with a point of view, not as a neutral record.</li>
    <li><strong>French divisions seen from outside.</strong> The first gas attack, 22 April 1915, fell on the French 45th and 87th Divisions. Those two rows are coded from the British account; the French official history (<cite>Les armées françaises dans la Grande Guerre</cite>) has not been used.</li>
    <li><strong>No German source.</strong> German intentions, reserves and objectives are as the British history reports or infers them. The Reichsarchiv history (<cite>Der Weltkrieg 1914 bis 1918</cite>) has not been used. Read those fields as British estimates.</li>
    <li><strong>Mostly British attacks.</strong> 16 of the 18 tested rows are British attacks; only the two French-held rows of 22 April are German gas attacks. Comparing the two sides needs more German attacks.</li>
    <li><strong>Ground as the only outcome.</strong> Success is scored as ground taken and whether the line broke. Attacks with limited aims, and casualties, are not scored.</li>
    <li><strong>Coarse countermeasures.</strong> Defences are scored 0–3. The real sequence (improvised pads, then respirators, then gas helmets) is not dated from issue orders.</li>
  </ul>
  <p>Each of these needs sources the project does not hold yet. Modern work for the next stage, not yet consulted: L. F. Haber, <cite>The Poisonous Cloud: Chemical Warfare in the First World War</cite> (Oxford, 1986); Albert Palazzo, <cite>Seeking Victory on the Western Front: The British Army and Chemical Warfare in World War I</cite> (Nebraska, 2000); Nick Lloyd, <cite>Loos 1915</cite> (Tempus, 2006).</p>
</section>

<section>
  <h2>Pages used for each attack</h2>
  <div class="tw"><table><thead><tr><th>Attack</th><th>Passages read</th><th></th></tr></thead><tbody>
  {"".join(rows)}
  </tbody></table></div>
  <p>Each coded value also stores the exact quotation it rests on, in the <a href="https://github.com/gelnagar/nmac/tree/main/cache/accepted">coded records on GitHub</a>.</p>
</section>
</main>
</body>
</html>
"""
    (ROOT / "out" / "sources.html").write_text(page, encoding="utf-8")
    print(f"out/sources.html: {len(rows)} attacks")


if __name__ == "__main__":
    main()
