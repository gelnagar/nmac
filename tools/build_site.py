"""Assemble the published NMAC site from out/ (run by .github/workflows/pages.yml).

  python tools/build_site.py _site

Copies out/, gives the fragment pages a proper document head, and adds a small bar to every page except the
home page, linking back to the NMAC home and to the projects list it is reached from. Source files in out/
are not changed. The bar hides itself when a page is shown inside another page (the series map's attack view).
"""
from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEAD = ('<!doctype html><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
        '<style>body{margin:0;font:14px system-ui}</style>\n')


def bar(up: str) -> str:
    return ('\n<style>body:has(#nmac-bar){padding-top:0!important}</style>'
            '<nav id="nmac-bar" aria-label="NMAC" style="position:relative;z-index:20;display:flex;flex-wrap:wrap;'
            'gap:6px 18px;padding:10px 16px;margin:0 0 20px;background:#0c0e11;'
            # the shadow carries the colour to both screen edges on pages whose body has side padding
            'box-shadow:0 0 0 100vmax #0c0e11;clip-path:inset(0 -100vmax);'
            'font:500 12px/1.4 ui-monospace,Consolas,monospace;letter-spacing:.08em;text-transform:uppercase">'
            + "".join(f'<a href="{href}" style="color:#fff">{text}</a>' for href, text in (
                (up or "./", "NMAC home"), (up + "explorer/", "Model"), (up + "nmac-map.html", "Maps"),
                (up + "pass-result.html", "Result"), ("/#projects", "All projects")))
            + '</nav>\n<script>if(window.self!==window.top)document.getElementById("nmac-bar").remove()</script>\n')


def with_bar(page: str, up: str) -> str:
    # After the opening <body> if there is one; otherwise before the first element that is page content.
    m = re.search(r"<body[^>]*>", page) or re.search(r"(?=<(?:div|main|header|section)\b)", page)
    if not m:
        raise ValueError("no place found for the site bar")
    return page[:m.end()] + bar(up) + page[m.end():]


def main(dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(ROOT / "out", dest, ignore=shutil.ignore_patterns("_*", "preview.html", "*.log"))
    for p in sorted(dest.rglob("*.html")):
        rel = p.relative_to(dest)
        page = p.read_text(encoding="utf-8")
        if rel.as_posix() != "index.html":
            page = with_bar(page, "../" * (len(rel.parts) - 1))
        if not page.lstrip().lower().startswith("<!doctype"):
            page = HEAD + page
        p.write_text(page, encoding="utf-8")
    (dest / ".nojekyll").touch()
    for name in ("pass-test.json", "pl4-leak-v2.json"):
        assert (dest / name).exists(), name
    print(f"site written to {dest}: {len(list(dest.rglob('*.html')))} pages")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "_site").resolve())
