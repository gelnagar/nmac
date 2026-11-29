"""Link out/theme.css into NMAC pages and drop the Google Fonts links (idempotent).

  python tools/mapview/apply_theme.py            # templates + every page in out/
The templates carry the link, so pages rebuilt by build.py / series.py keep the theme.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
GOOGLE = re.compile(r'\s*<link rel="preconnect" href="https://fonts\.(googleapis|gstatic)\.com"[^>]*>|\s*<link rel="stylesheet" href="https://fonts\.googleapis\.com/css2[^>]*>')

def patch(p: Path, href: str) -> bool:
    s = p.read_text(encoding="utf-8")
    t = GOOGLE.sub("", s)
    if 'theme.css"' not in t:
        t = t.replace("</style>", f'</style>\n<link rel="stylesheet" href="{href}">', 1)
    if t != s:
        p.write_text(t, encoding="utf-8")
    return t != s

pages = [(p, "theme.css") for p in (ROOT / "out").glob("*.html")]
pages += [(p, "../theme.css") for p in (ROOT / "out" / "explorer").glob("*.html")]
pages += [(ROOT / "tools/mapview/template.html", "theme.css"), (ROOT / "tools/mapview/series.html", "theme.css"),
          (ROOT / "tools/explorer/template.html", "../theme.css")]
for p, href in pages:
    if p.exists():
        print(("patched " if patch(p, href) else "ok      ") + str(p.relative_to(ROOT)))
