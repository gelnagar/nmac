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
TITLE, SUBTITLE = "The Leman", "Applied Mathematical Lessons from World War One"
# The section index, in reading order: what it is, how the model works, what it rests on, what it found.
# Each entry: (group label or None, ((href, text), ...)).
INDEX = (
    (None, (("", "Overview"),)),
    ("The model", (("logic.html", "How it works"), ("explorer/", "Explorer"), ("board.html", "Counterfactuals"))),
    ("The evidence", (("nmac-map.html", "Maps"), ("sources.html", "Sources"))),
    (None, (("pass-result.html", "Result"),)),
)


def current(rel: str) -> str:
    """Which index entry a page belongs to: every attack map counts as Maps."""
    if rel == "index.html":
        return ""
    if rel.endswith("-map.html"):
        return "nmac-map.html"
    return "explorer/" if rel.startswith("explorer/") else rel


# "Plain view" switches the 1917 newspaper look off: the theme stylesheet is disabled and each page falls back to
# its own plain styles. The choice is remembered in the visitor's browser and applies to every NMAC page,
# including a page shown inside another. The bar needs a few plain styles of its own, since the theme styled it.
PLAIN = ('<style>'
         'html.plain #nmac-bar{display:flex;flex-wrap:wrap;align-items:center;gap:6px 18px;padding:10px 16px;margin:0 0 20px;'
         'background:#0c0e11;font:500 12px/1.4 ui-monospace,Consolas,monospace;letter-spacing:.08em;text-transform:uppercase}'
         'html.plain #nmac-bar .top,html.plain #nmac-bar nav,html.plain #nmac-bar .grp{display:contents}'
         'html.plain #nmac-bar .grp i{color:#9aa3b0;font-style:normal}html.plain #nmac-bar a[aria-current]{text-decoration:underline}'
         'html.plain #nmac-bar .ear,html.plain #nmac-bar .folio,html.plain #nmac-bar .plate small{display:none}'
         'html.plain #nmac-bar a,html.plain #nmac-bar .plate b{color:#fff;font:inherit;text-decoration:none}'
         'html.plain #nmac-style{margin-left:auto;background:none;color:#fff;border:1px solid #fff;font:inherit;padding:2px 8px;cursor:pointer}'
         'html.plain #nmac-foot{border-top:1px solid;font:12px/1.5 ui-monospace,Consolas,monospace;opacity:.8}'
         '</style>'
         '<script>(function(){var K="nmac-plain",d=document,b=d.getElementById("nmac-style");'
         'function get(){try{return localStorage.getItem(K)==="1"}catch(e){return false}}'
         'function set(on){d.documentElement.classList.toggle("plain",on);'
         'd.querySelectorAll(\'link[rel="stylesheet"][href$="theme.css"]\').forEach(function(l){l.disabled=on});'
         'if(b){b.textContent=on?"Newspaper view":"Plain view";b.setAttribute("aria-pressed",on?"true":"false")}}'
         'set(get());if(b)b.addEventListener("click",function(){var on=!d.documentElement.classList.contains("plain");'
         'try{localStorage.setItem(K,on?"1":"0")}catch(e){}set(on);'
         'd.querySelectorAll("iframe").forEach(function(f){try{f.contentWindow.location.reload()}catch(e){}})})})()</script>\n')


def bar(up: str, home: bool = False, here: str = "") -> str:
    """The masthead, laid out as on a 1917 front page: two ears, the nameplate, a folio line, the section index.
    Styled in out/theme.css (#nmac-bar)."""
    def link(href: str, text: str) -> str:
        cur = ' aria-current="page"' if href == here else ""
        return f'<a href="{up}{href}"{cur}>{text}</a>' if href else f'<a href="{up or "./"}"{cur}>{text}</a>'

    groups = "".join(
        '<span class="grp">' + (f'<i>{label}</i>' if label else "") + "".join(link(h, t) for h, t in items) + '</span>'
        for label, items in INDEX)
    return ('\n<style>body:has(#nmac-bar){padding-top:0!important}</style>'
            '<div id="nmac-bar"' + ('' if home else ' class="inner"') + '><div class="top">'
            '<div class="ear">A model of how long a new method of attack keeps its advantage. Western Front, 1915–16.</div>'
            f'<a class="plate" href="{up or "./"}" aria-label="{TITLE}: overview"><small>{SUBTITLE}</small><b>{TITLE}</b></a>'
            '<div class="ear">Result: the sources cannot fix the answer. The test was set before the model was fitted.</div>'
            '</div><div class="folio"><span>NMAC version 0.2</span><span>gordonelnagar.dev/nmac, 30 November 2026.</span>'
            '<span>18 case records</span></div>'
            f'<nav aria-label="Sections">{groups}'
            '<span class="grp util"><a href="/#projects">All projects</a>'
            '<button type="button" id="nmac-style" aria-pressed="false">Plain view</button></span></nav>'
            '</div>\n' + PLAIN)


def footer(up: str) -> str:
    return (f'\n<footer id="nmac-foot" style="{FOOT_STYLE}">{TITLE} · NMAC version 0.2 · Gordon Elnagar · 30 November 2026 · '
            f'<a href="{up or "./"}#cite">How to cite</a> · <a href="{up}sources.html#limits">Limits of the source</a> · '
            '<a href="https://github.com/gelnagar/nmac">GitHub</a> · MIT licence</footer>\n'
            # inside another page (the series map's attack view) the frame shows neither masthead nor footer
            '<script>if(window.self!==window.top){document.documentElement.classList.add("framed");'
            'for(const id of ["nmac-bar","nmac-foot"])document.getElementById(id)?.remove()}</script>\n')


def with_frame(page: str, up: str, home: bool = False, here: str = "") -> str:
    """One frame on every page: the bar after <body> (or before the first content element), the footer at the end."""
    m = re.search(r"<body[^>]*>", page) or re.search(r"(?=<(?:div|main|header|section)\b)", page)
    if not m:
        raise ValueError("no place found for the site bar")
    page = page[:m.end()] + bar(up, home, here) + page[m.end():]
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
        page = with_frame(page, "../" * (len(rel.parts) - 1), rel.as_posix() == "index.html", current(rel.as_posix()))
        p.write_text(page, encoding="utf-8")
    (dest / ".nojekyll").touch()
    for name in ("pass-test.json", "pl4-leak-v2.json", "sensitivity.json"):
        assert (dest / name).exists(), name
    print(f"site written to {dest}: {len(list(dest.rglob('*.html')))} pages")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "_site").resolve())
