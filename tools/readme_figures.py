"""Figures for the README (docs/img/*.svg).

  python tools/readme_figures.py

Draws five SVGs from the project's own files:
  evidence-chain.svg   how a passage of history becomes a coded row
  ontology.svg         the objects the case base is made of, and their links
  mechanism.svg        the simulation, step by step
  window.svg           the effective window under both pilot fits
  casebase.svg         every drafted row on a timeline, by campaign and kind

The window and case-base figures read out/explorer/model.json, data/meta and
data/cases, so re-run this after a refit or after new rows are assembled.
All styling is inline; each SVG carries its own dark panel so it reads the
same on light and dark GitHub themes.
"""
from __future__ import annotations

import json
import sys
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
OUT = ROOT / "docs" / "img"

BG, PANEL, PANEL2, LINE = "#1C2127", "#252A31", "#2F343C", "#404854"
TEXT, MUTED, FAINT = "#F6F7F9", "#ABB3BF", "#738091"
BLUE, GREEN, ORANGE, RED, GOLD = "#4C90F0", "#32A467", "#EC9A3C", "#E76A6E", "#FBD065"
SANS = "Inter, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "'SFMono-Regular', Consolas, Menlo, monospace"


def svg(w, h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'role="img" aria-label="{escape(title)}" font-family="{SANS}">'
            f'<title>{escape(title)}</title>'
            f'<rect width="{w}" height="{h}" rx="10" fill="{BG}"/>{body}</svg>\n')


def t(x, y, s, size=13, fill=TEXT, weight=400, anchor="start", font=None, ls=None):
    f = f' font-family="{font}"' if font else ""
    l = f' letter-spacing="{ls}"' if ls else ""
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
            f'text-anchor="{anchor}"{f}{l}>{escape(s)}</text>')


def label(x, y, s, fill=MUTED):
    return t(x, y, s.upper(), 10.5, fill, 600, ls="1.2")


def box(x, y, w, h, stroke=LINE, fill=PANEL, rx=6, sw=1):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def arrow(x1, y1, x2, y2, color=FAINT, dash=False):
    d = ' stroke-dasharray="4 4"' if dash else ""
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1.5"{d} '
            f'marker-end="url(#ah)"/>')


DEFS = (f'<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        f'orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{FAINT}"/></marker></defs>')


def header(w, eyebrow, title, sub=None):
    s = label(28, 34, eyebrow, BLUE) + t(28, 60, title, 19, TEXT, 600)
    if sub:
        s += t(28, 82, sub, 13, MUTED)
    return s + f'<line x1="28" y1="{96 if sub else 76}" x2="{w - 28}" y2="{96 if sub else 76}" stroke="{LINE}"/>'


# ------------------------------------------------------------ evidence chain
def evidence_chain():
    W, H = 980, 320
    steps = [
        ("SOURCE", "Passage", ["Official-history text", "page-cited, OCR checked"], MUTED),
        ("MASK", "Names hidden", ["places, units, people,", "dates become tokens"], BLUE),
        ("BLIND CODE", "Situation", ["force ratio, warning,", "reserves, objective"], BLUE),
        ("THEN", "Outcome", ["break, exploitation,", "depth gained"], ORANGE),
        ("REVIEW", "Human values", ["maps and decisions", "outrank the coder"], GOLD),
        ("ROW", "Case row", ["complete rows only", "enter the model"], GREEN),
    ]
    b = DEFS + header(W, "Evidence chain", "From a page of history to a row the model can use",
                      "Every value keeps its quote and page. The situation is coded before anyone reads how the attack ended.")
    bw, gap, y0 = 140, 18, 136
    for i, (k, name, lines, col) in enumerate(steps):
        x = 28 + i * (bw + gap)
        b += box(x, y0, bw, 128)
        b += f'<rect x="{x}" y="{y0}" width="{bw}" height="3" rx="1.5" fill="{col}"/>'
        b += label(x + 14, y0 + 26, k, col)
        b += t(x + 14, y0 + 50, name, 15, TEXT, 600)
        for j, ln in enumerate(lines):
            b += t(x + 14, y0 + 76 + j * 18, ln, 12, MUTED)
        if i < len(steps) - 1:
            b += arrow(x + bw + 2, y0 + 64, x + bw + gap - 2, y0 + 64)
    # the wall between masked and unmasked work
    xw = 28 + 3 * (bw + gap) - gap / 2
    b += f'<line x1="{xw}" y1="{y0 - 14}" x2="{xw}" y2="{y0 + 140}" stroke="{ORANGE}" stroke-width="1.5" stroke-dasharray="3 4"/>'
    b += t(xw - 8, y0 - 2, "blind", 11, BLUE, 600, "end") + t(xw + 8, y0 - 2, "unmasked", 11, ORANGE, 600)
    b += t(28, H - 24, "Each coding job goes to a fresh coder that sees only its own passages and the coding rules. "
           "Quotes are checked character for character on intake.", 12, FAINT)
    return svg(W, H, b, "Evidence chain from source passage to case row")


# ------------------------------------------------------------------ ontology
def ontology():
    W, H = 980, 470
    b = DEFS + header(W, "Case base", "What the case base is made of",
                      "Objects and the links between them. Properties shown are the ones the model reads.")

    def obj(x, y, w, name, kind, props, col):
        h = 44 + 19 * len(props)
        s = box(x, y, w, h, LINE, PANEL)
        s += f'<rect x="{x}" y="{y}" width="{w}" height="34" rx="6" fill="{PANEL2}"/>'
        s += f'<rect x="{x}" y="{y + 28}" width="{w}" height="6" fill="{PANEL2}"/>'
        s += f'<circle cx="{x + 18}" cy="{y + 17}" r="5" fill="{col}"/>'
        s += t(x + 30, y + 22, name, 14, TEXT, 600) + t(x + w - 12, y + 22, kind, 10.5, FAINT, 500, "end", MONO)
        for i, (k, v) in enumerate(props):
            s += t(x + 14, y + 56 + 19 * i, k, 12, MUTED, 400, font=MONO)
            s += t(x + w - 12, y + 56 + 19 * i, v, 12, FAINT, 400, "end")
        return s

    b += obj(28, 120, 200, "Campaign", "object", [("name", "text"), ("method series", "link")], ORANGE)
    b += obj(28, 260, 200, "Attack", "object", [("date", "day"), ("method", "enum"),
                                                ("months since first use", "τ"),
                                                ("warning", "0–3"), ("countermeasures", "0–3")], ORANGE)
    b += obj(330, 150, 270, "Row", "one formation, one day", [
        ("kind", "novel · control · neighbour"), ("force ratio", "r"), ("reserves in reach", "0–3"),
        ("objective depth", "km"), ("front width", "km"), ("broke", "yes / no"),
        ("exploited", "yes / no"), ("depth gained", "km")], BLUE)
    b += obj(700, 120, 252, "Passage", "evidence", [("source", "volume · page"), ("text", "quoted"),
                                                    ("masked for", "situation jobs")], MUTED)
    b += obj(700, 250, 252, "Coding", "per field", [("value", "number / enum"), ("quote", "from a passage"),
                                                    ("confidence", "0–1"), ("coder", "model · prompt")], BLUE)
    b += obj(700, 375, 252, "Human value", "per field", [("value", "overrides coding"),
                                                         ("basis", "map · text · rule")], GOLD)

    def link(x1, y1, x2, y2, s, lx, ly):
        return arrow(x1, y1, x2, y2) + t(lx, ly, s, 11, FAINT, 500, "middle", MONO)

    b += link(128, 202, 128, 258, "has attacks", 128, 236)
    b += link(230, 320, 328, 260, "split into rows", 278, 280)
    b += link(698, 300, 602, 270, "fills", 650, 278)
    b += link(698, 405, 602, 330, "wins over", 650, 383)
    b += link(826, 222, 826, 248, "cites", 862, 240)
    b += f'<path d="M 420 150 C 420 112, 520 112, 520 148" fill="none" stroke="{FAINT}" stroke-width="1.5" stroke-dasharray="4 4" marker-end="url(#ah)"/>'
    b += t(470, 110, "neighbour of · matched to", 11, FAINT, 500, "middle", MONO)
    return svg(W, H, b, "Case base object model")


# ----------------------------------------------------------------- mechanism
def mechanism():
    W, H = 980, 410
    b = DEFS + header(W, "The model", "An ordinary trench fight, plus a shock that fades",
                      "Remove the new method and the model is a plain attrition fight. The method can only act through shock and panic.")
    y = 128

    def stage(x, w, head, eq, lines, col):
        s = box(x, y, w, 210) + f'<rect x="{x}" y="{y}" width="{w}" height="3" rx="1.5" fill="{col}"/>'
        s += label(x + 16, y + 28, head, col)
        for i, e in enumerate(eq):
            s += t(x + 16, y + 56 + 20 * i, e, 13.5, TEXT, 500, font=MONO)
        for i, ln in enumerate(lines):
            s += t(x + 16, y + 112 + 19 * i, ln, 12, MUTED)
        return s

    b += stage(28, 214, "1 · Novelty left", ["ν = n·e^(−λτ)", "  ·(1−κw·w)(1−κc·c)"],
               ["Full at first use.", "Fades with months since", "first use (λ), and with", "warning and countermeasures."], BLUE)
    b += stage(262, 214, "2 · Two channels", ["D₀ = 1 − φ₀ν", "βd = β₀(1 − ψν)"],
               ["Shock: some defenders are", "out of action at the start.", "Panic: the line breaks after", "smaller losses."], BLUE)
    b += stage(496, 214, "3 · The fight", ["dA/dt = −b·D", "dD/dt = −a·A"],
               ["Lanchester square law.", "The defender fights better", "per man (b > a): the trench", "war's built-in advantage."], MUTED)
    b += stage(730, 222, "4 · Outcome", ["1 − D ≥ βd → break", "d ≥ zone → exploit"],
               ["Break when losses pass the", "breaking point. Reserves set", "how far a break is pushed;", "past the zone = exploited."], GREEN)
    for x in (244, 478, 712):
        b += arrow(x, y + 105, x + 16, y + 105)
    b += t(28, H - 26, "Five quantities are fitted to history (λ, φ₀, ψ, κw, κc). The rest are set by assumption and tested by "
           "sensitivity runs.", 12, FAINT)
    return svg(W, H, b, "Simulation mechanism in four stages")


# -------------------------------------------------------------------- window
def window_fig():
    from nmac.sim import Params
    from nmac.window import Reference, effective_window
    m = json.loads((ROOT / "out" / "explorer" / "model.json").read_text(encoding="utf-8"))
    curves = {}
    for k in ("fixed", "fitted"):
        w = effective_window(Params(**m["fits"][k]), Reference(), n_rep=3000)
        curves[k] = (w.taus, w.excess, w.months, w.censored)
    W, H = 980, 460
    n_rows = len(m["cases"])
    b = DEFS + header(W, "The window", "How fast the advantage fades, under two versions of the model",
                      f"Extra chance of breaking the line because the method was used. Fit on {n_rows} rows. "
                      "The pre-registered test failed: STOP.")
    x0, x1, y0, y1 = 90, 690, 128, 360
    ymax = max(0.05, float(max(c[1].max() for c in curves.values())))
    ymax = (int(ymax * 10) + 1) / 10
    X = lambda v: x0 + (x1 - x0) * v / 24
    Y = lambda v: y1 - (y1 - y0) * v / ymax
    for v in [i / 10 for i in range(0, int(ymax * 10) + 1)]:
        b += f'<line x1="{x0}" y1="{Y(v):.1f}" x2="{x1}" y2="{Y(v):.1f}" stroke="{LINE}" stroke-width="{1 if v else 1.2}"/>'
        b += t(x0 - 10, Y(v) + 4, f"{v:.1f}", 11, FAINT, 400, "end", MONO)
    for mo in range(0, 25, 3):
        b += t(X(mo), y1 + 20, str(mo), 11, FAINT, 400, "middle", MONO)
    b += t((x0 + x1) / 2, y1 + 42, "months since the method was first used", 12, MUTED, 500, "middle")
    b += (f'<text x="34" y="{(y0 + y1) / 2}" font-size="12" fill="{MUTED}" font-weight="500" text-anchor="middle" '
          f'transform="rotate(-90 34 {(y0 + y1) / 2})">extra chance of a break</text>')
    for k, col in (("fitted", BLUE), ("fixed", ORANGE)):
        taus, ex, mo, cens = curves[k]
        pts = " ".join(f"{X(a):.1f},{Y(max(e, 0)):.1f}" for a, e in zip(taus, ex))
        b += f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4" stroke-linejoin="round"/>'
        if mo == mo and not cens:  # nan = no effect; censored = never halves
            half = 0.5 * float(ex[0])
            b += f'<line x1="{X(mo):.1f}" y1="{Y(half):.1f}" x2="{X(mo):.1f}" y2="{y1}" stroke="{col}" stroke-dasharray="3 3"/>'
            b += f'<circle cx="{X(mo):.1f}" cy="{Y(half):.1f}" r="4.5" fill="{BG}" stroke="{col}" stroke-width="2"/>'
    # legend / readout
    lx = 720
    b += box(lx, y0, 232, 250, LINE, PANEL)
    b += label(lx + 16, y0 + 28, "Effective window", MUTED)
    for i, (k, col, name, note) in enumerate((
            ("fitted", BLUE, "All five fitted", "warning and countermeasures"),
            ("fixed", ORANGE, "Erosion held fixed", "time alone does the work"))):
        mo = curves[k][2]
        yy = y0 + 62 + i * 82
        b += f'<rect x="{lx + 16}" y="{yy - 10}" width="14" height="4" rx="2" fill="{col}"/>'
        b += t(lx + 38, yy - 4, name, 13, TEXT, 600)
        shown = ("no effect" if mo != mo else f"{mo:.0f}+ months" if curves[k][3]
                 else f"{mo:.1f} months" if mo >= 1 else f"{mo * 30.4:.0f} days")
        b += t(lx + 16, yy + 24, shown, 22, col, 600, font=MONO)
        b += t(lx + 16, yy + 44, note, 11.5, FAINT)
    b += t(lx + 16, y0 + 214, "Window = time for the extra", 11.5, MUTED)
    b += t(lx + 16, y0 + 232, "chance to halve.", 11.5, MUTED)
    b += t(28, H - 20, f"Reference attack: force ratio {Reference().force_ratio:g}, no warning, no countermeasures, "
           f"reserves 1 of 3, objective {Reference().objective_depth_km:g} km. The test allowed a factor of 2 between them.",
           12, FAINT)
    return svg(W, H, b, "Effective window under two versions of the model")


# ------------------------------------------------------------------ casebase
def casebase():
    metas = {}
    for f in sorted((ROOT / "data" / "meta").glob("*.json")):
        metas[f.stem] = json.loads(f.read_text(encoding="utf-8"))
    complete = {f.stem for f in (ROOT / "data" / "cases").glob("*.json") if not f.stem.startswith("_")}
    camps = []
    for cid, m in sorted(metas.items(), key=lambda kv: kv[1]["date"]):
        if m["campaign_id"] not in camps:
            camps.append(m["campaign_id"])
    names = {"nchap-1915": "Neuve Chapelle", "neuve-chapelle-1915": "Neuve Chapelle", "trench-1916": "Hulluch", "ypres-1915": "Second Ypres", "artois-1915": "Aubers Ridge",
             "festubert-1915": "Festubert", "givenchy-1915": "Givenchy", "bellewaarde-1915": "Bellewaarde",
             "hooge-1915": "Hooge", "loos-1915": "Loos", "hulluch-1916": "Hulluch", "somme-1916": "Somme, 1 July"}
    W = 980
    lane = 34
    y0 = 130
    H = y0 + lane * len(camps) + 96
    d0, d1 = date(1915, 3, 1).toordinal(), date(1916, 7, 31).toordinal()
    x0, x1 = 200, 952
    X = lambda d: x0 + (x1 - x0) * (d.toordinal() - d0) / (d1 - d0)
    n_c = len([c for c in metas if c in complete])
    b = header(W, "Case base", "Every drafted row, by campaign and date",
               f"{len(metas)} rows drafted; {n_c} complete enough to fit. Filled marks are complete.")
    for m_ in [date(1915, mo, 1) for mo in range(3, 13)] + [date(1916, mo, 1) for mo in range(1, 8)]:
        x = X(m_)
        b += f'<line x1="{x:.1f}" y1="{y0 - 8}" x2="{x:.1f}" y2="{y0 + lane * len(camps)}" stroke="{PANEL2}"/>'
        if m_.month in (1, 4, 7, 10):
            b += t(x + 3, y0 + lane * len(camps) + 18, m_.strftime("%b %Y" if m_.month == 1 or m_ == date(1915, 4, 1) else "%b"), 11, FAINT, 400, font=MONO)
    for i, c in enumerate(camps):
        yy = y0 + lane * i + lane / 2
        b += t(28, yy + 4, names.get(c, c), 12.5, MUTED, 500)
        b += f'<line x1="{x0}" y1="{yy}" x2="{x1}" y2="{yy}" stroke="{LINE}" stroke-dasharray="1 4"/>'
    # stack rows that share a day
    seen = {}
    for cid, m in sorted(metas.items()):
        d = date.fromisoformat(m["date"])
        i = camps.index(m["campaign_id"])
        k = (i, d)
        j = seen.get(k, 0)
        seen[k] = j + 1
        x = X(d) + j * 9
        yy = y0 + lane * i + lane / 2
        col = {"novel": BLUE, "control": GREEN}[m["kind"]]
        if m.get("neighbour_of"):
            col = GOLD
        fill = col if cid in complete else BG
        if m["kind"] == "novel":
            b += f'<circle cx="{x:.1f}" cy="{yy}" r="5.5" fill="{fill}" stroke="{col}" stroke-width="1.8"/>'
        elif m.get("neighbour_of"):
            b += f'<path d="M{x:.1f} {yy - 6.5}l6.5 6.5l-6.5 6.5l-6.5-6.5z" fill="{fill}" stroke="{col}" stroke-width="1.8"/>'
        else:
            b += f'<rect x="{x - 5:.1f}" y="{yy - 5}" width="10" height="10" fill="{fill}" stroke="{col}" stroke-width="1.8"/>'
    ly = H - 34
    b += f'<circle cx="34" cy="{ly - 4}" r="5.5" fill="{BLUE}"/>' + t(46, ly, "new method used", 12, MUTED)
    b += f'<rect x="176" y="{ly - 9}" width="10" height="10" fill="{GREEN}"/>' + t(194, ly, "ordinary attack (control)", 12, MUTED)
    b += f'<path d="M370 {ly - 10.5}l6.5 6.5l-6.5 6.5l-6.5-6.5z" fill="{GOLD}"/>' + t(384, ly, "same-day neighbour", 12, MUTED)
    b += f'<circle cx="540" cy="{ly - 4}" r="5.5" fill="{BG}" stroke="{MUTED}" stroke-width="1.8"/>' + t(552, ly, "hollow = gaps still open", 12, MUTED)
    return svg(W, H, b, "Timeline of drafted case rows")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in (("evidence-chain", evidence_chain), ("ontology", ontology), ("mechanism", mechanism),
                     ("window", window_fig), ("casebase", casebase)):
        (OUT / f"{name}.svg").write_text(fn(), encoding="utf-8")
        print("wrote", f"docs/img/{name}.svg")


if __name__ == "__main__":
    main()
