"""Classify heavy line symbols on a sketch plate (dashes, dots, crosses, solid).

Thin features (roads, streams, lettering hairlines) are removed by a
morphological opening; what is left is grouped into connected components and
labelled by shape. Used to tell apart the dated lines on Sketch B (Ypres),
whose legend separates them only by dash pattern.

  classify(mask, open_px=5) -> list of dict(cx, cy, area, length, width, fill, kind)
  overlay(img_path, comps, out_path, box, scale)
"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

KIND_COL = {"dot": (0, 150, 255), "smalldot": (0, 200, 120), "dash": (230, 40, 40),
            "cross": (200, 0, 200), "solid": (255, 140, 0), "other": (170, 170, 170)}


def classify(mask: np.ndarray, open_px: int = 5) -> list[dict]:
    st = np.ones((open_px, open_px), bool)
    thick = ndi.binary_opening(mask, structure=st)
    lab, n = ndi.label(thick, structure=np.ones((3, 3)))
    out = []
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        if sl is None:
            continue
        comp = lab[sl] == i
        area = int(comp.sum())
        if area < 20:
            continue
        ys, xs = np.nonzero(comp)
        xs = xs + sl[1].start
        ys = ys + sl[0].start
        cov = np.cov(np.vstack([xs, ys])) if area > 2 else np.eye(2)
        ev = np.sort(np.linalg.eigvalsh(cov))[::-1]
        length = 4 * np.sqrt(max(ev[0], 1e-6))
        width = 4 * np.sqrt(max(ev[1], 1e-6))
        h, w = comp.shape
        fill = area / (h * w)
        asp = length / max(width, 1e-6)
        if length > 160:
            kind = "solid"
        elif asp < 1.6 and fill > 0.55 and 120 <= area <= 900:
            kind = "dot"
        elif asp < 1.8 and fill > 0.5 and area < 120:
            kind = "smalldot"
        elif asp < 1.6 and fill < 0.5 and 150 <= area <= 1200:
            kind = "cross"
        elif asp >= 2.0 and 18 <= length <= 160:
            kind = "dash"
        else:
            kind = "other"
        out.append(dict(cx=float(xs.mean()), cy=float(ys.mean()), area=area, length=float(length),
                        width=float(width), fill=float(fill), kind=kind, label=i))
    return out


def overlay(img_path: str, comps: list[dict], out_path: str, box=None, scale: float = 0.5,
            grid: int = 100) -> None:
    im = Image.open(img_path).convert("L").point(lambda v: 170 + v // 3).convert("RGB")
    d = ImageDraw.Draw(im)
    for c in comps:
        r = max(6, min(18, c["length"] / 2))
        d.ellipse([c["cx"] - r, c["cy"] - r, c["cx"] + r, c["cy"] + r], outline=KIND_COL[c["kind"]], width=4)
    x0, y0, x1, y1 = box or (0, 0, im.width, im.height)
    for x in range((x0 // grid + 1) * grid, x1, grid):
        d.line([(x, y0), (x, y1)], fill=(150, 170, 255), width=1)
    for y in range((y0 // grid + 1) * grid, y1, grid):
        d.line([(x0, y), (x1, y)], fill=(150, 170, 255), width=1)
    for x in range((x0 // 200 + 1) * 200, x1, 200):
        for y in range((y0 // 200 + 1) * 200, y1, 200):
            d.text((x + 3, y + 3), f"{x},{y}", fill=(0, 0, 180))
    im.crop((x0, y0, x1, y1)).resize((int((x1 - x0) * scale), int((y1 - y0) * scale))).save(out_path)
