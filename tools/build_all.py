"""Rebuild every generated page in out/ from its sources, in dependency order.

  python tools/build_all.py

Page text lives in the templates (tools/*/template.html, tools/mapview/series.html), the map data (geo/), the
case records (data/) and the hand-written pages in out/ (index, logic, pass-result, archive). Nothing edits a
built page after it is built. Fitting is separate: tools/explorer_export.py refits and writes out/explorer/model.json.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ATTACKS = sorted(p.stem for p in (ROOT / "geo").glob("*.geojson") if not p.stem.endswith("-series"))
STEPS = ([["tools/mapview/build.py", a] for a in ATTACKS] +
         [["tools/mapview/series.py"], ["tools/build_sources.py"], ["tools/explorer/build.py"], ["tools/thread/build.py"],
          ["tools/board/build.py"], ["tools/mapview/apply_theme.py"]])


def main() -> None:
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONIOENCODING="utf-8")
    for step in STEPS:
        r = subprocess.run([sys.executable, *step], cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8")
        line = (r.stdout.strip().splitlines() or [""])[0]
        print(f"{'ok ' if r.returncode == 0 else 'ERR'} {' '.join(step):40s} {line[:70]}")
        if r.returncode:
            sys.exit(r.stderr)


if __name__ == "__main__":
    main()
