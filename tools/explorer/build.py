"""Inline out/explorer/model.json into the template -> out/explorer/index.html."""
from pathlib import Path
R = Path(__file__).resolve().parents[2]
t = (Path(__file__).parent / "template.html").read_text(encoding="utf-8")
m = (R / "out" / "explorer" / "model.json").read_text(encoding="utf-8")
t = t.replace("/*SIM*/", (R / "tools" / "sim.js").read_text(encoding="utf-8"))
(R / "out" / "explorer" / "index.html").write_text(t.replace("/*MODEL*/null", m), encoding="utf-8")
print("out/explorer/index.html", len(t) + len(m), "bytes")
# Local preview copy with the skeleton the Artifact host adds at publish time.
page = (R / "out" / "explorer" / "index.html").read_text(encoding="utf-8")
(R / "out" / "explorer" / "preview.html").write_text(
    '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, '
    'initial-scale=1, viewport-fit=cover"><style>body{margin:0;font:14px system-ui}</style>' + page,
    encoding="utf-8")
