"""Assemble the published NMAC site from out/ (run by .github/workflows/pages.yml).

  python tools/build_site.py _site

Copies out/ and gives every page the same frame: a bar linking the NMAC pages and the projects list it is reached
from, and a footer with version, author and citation. Source files in out/
are not changed. The frame hides itself when a page is shown inside another page (the series map's attack view).
"""
from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


FOOT_STYLE = "position:relative;z-index:20;margin:32px 0 0;padding:14px 16px"
SECTIONS = (("board.html", "Counterfactual board"), ("explorer/", "Model"), ("nmac-map.html", "Maps"),
            ("pass-result.html", "Result"), ("sources.html", "Sources"))


def bar(up: str, home: bool = False) -> str:
    """The masthead, laid out as on a 1917 front page: two ears, the nameplate, a folio line, the section index.
    Styled in out/theme.css (#nmac-bar)."""
    links = "".join(f'<a href="{up}{href}">{text}</a>' for href, text in SECTIONS)
    return ('\n<style>body:has(#nmac-bar){padding-top:0!important}</style>'
            '<div id="nmac-bar"' + ('' if home else ' class="inner"') + '><div class="top">'
            '<div class="ear">A model of how long a new method of attack keeps its advantage. Western Front, 1915–16.</div>'
            f'<a class="plate" href="{up or "./"}" aria-label="NMAC home"><small>Novel-Method Analysis Capability</small><b>NMAC</b></a>'
            '<div class="ear">Result: the sources cannot fix the answer. The test was set before the model was fitted.</div>'
            '</div><div class="folio"><span>Version 0.2</span><span>gordonelnagar.dev/nmac, 30 November 2026.</span>'
            '<span>18 case records</span></div>'
            f'<nav aria-label="NMAC"><a href="{up or "./"}">Front page</a>{links}<a href="/#projects">All projects</a></nav>'
            '</div>\n')


def footer(up: str) -> str:
    return (f'\n<footer id="nmac-foot" style="{FOOT_STYLE}">NMAC version 0.2 · Gordon Elnagar · 30 November 2026 · '
            f'<a href="{up or "./"}#cite">How to cite</a> · <a href="{up}sources.html#limits">Limits of the source</a> · '
            '<a href="https://github.com/gelnagar/nmac">GitHub</a> · MIT licence</footer>\n'
            # inside another page (the series map's attack view) the frame shows neither masthead nor footer
            '<script>if(window.self!==window.top){document.documentElement.classList.add("framed");'
            'for(const id of ["nmac-bar","nmac-foot"])document.getElementById(id)?.remove()}</script>\n')


def with_frame(page: str, up: str, home: bool = False) -> str:
    """One frame on every page: the bar after <body> (or before the first content element), the footer at the end."""
    m = re.search(r"<body[^>]*>", page) or re.search(r"(?=<(?:div|main|header|section)\b)", page)
    if not m:
        raise ValueError("no place found for the site bar")
    page = page[:m.end()] + bar(up, home) + page[m.end():]
    end = page.rfind("</body>")
    return page[:end] + footer(up) + page[end:] if end >= 0 else page + footer(up)


def main(dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(ROOT / "out", dest, ignore=shutil.ignore_patterns("_*", "preview.html", "*.log", "map-plan.html"))
    for p in sorted(dest.rglob("*.html")):
        rel = p.relative_to(dest)
        page = p.read_text(encoding="utf-8")
        if not page.lstrip().lower().startswith("<!doctype"):
            raise ValueError(f"{rel}: every page must be a complete document")
        page = with_frame(page, "../" * (len(rel.parts) - 1), rel.as_posix() == "index.html")
        p.write_text(page, encoding="utf-8")
    (dest / ".nojekyll").touch()
    for name in ("pass-test.json", "pl4-leak-v2.json", "sensitivity.json"):
        assert (dest / name).exists(), name
    print(f"site written to {dest}: {len(list(dest.rglob('*.html')))} pages")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "_site").resolve())
