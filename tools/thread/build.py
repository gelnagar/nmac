"""Build out/thread.js: the model drawn as small figures, for the overview and the "How it works" page.

  python tools/thread/build.py

Inlines the one browser simulator (tools/sim.js) and the fitted model (out/explorer/model.json, without the
bootstrap refits and port checks, which the figures do not use) into tools/thread/thread.js.
"""
import json
from pathlib import Path

R = Path(__file__).resolve().parents[2]
m = json.loads((R / "out" / "explorer" / "model.json").read_text(encoding="utf-8"))
m = {k: v for k, v in m.items() if k in ("fixed", "fits", "reference", "cases")}
t = (Path(__file__).parent / "thread.js").read_text(encoding="utf-8")
t = t.replace("/*SIM*/", (R / "tools" / "sim.js").read_text(encoding="utf-8"))
t = t.replace("/*MODEL*/null", json.dumps(m, separators=(",", ":"), ensure_ascii=False))
(R / "out" / "thread.js").write_text(t, encoding="utf-8")
print("out/thread.js", len(t), "bytes")
