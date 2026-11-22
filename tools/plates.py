"""Georeference a scanned sketch map and trace its lines (map plan, step 1).

A plate is a page image rendered from a scan (pdftoppm, 400 dpi grey).
  fit(control)        affine pixel -> lon/lat from >= 4 village points; returns
                      the transform and the residual of each point in metres
  trace(img, waypts)  follow dark pixels between hand-set waypoints with a
                      shortest path, so a line needs a few points, not hundreds
  simplify(path, tol) Douglas-Peucker in pixels

Waypoints are set by eye on gridded crops; the path between them snaps to the
printed line. Thick printed lines (trench lines) are cheapest to follow.
Only numpy, scipy and Pillow.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra


def load(path: str) -> np.ndarray:
    """Dark-pixel mask of a plate."""
    return np.array(Image.open(path).convert("L")) < 128


def fit(control: list[dict]) -> tuple[np.ndarray, list[float]]:
    """control: [{"px": [x, y], "lonlat": [lon, lat], "name": ...}].
    Returns 2x3 matrix M with [lon, lat] = M @ [x, y, 1], and residuals (m)."""
    P = np.array([[c["px"][0], c["px"][1], 1.0] for c in control])
    G = np.array([c["lonlat"] for c in control])
    M, *_ = np.linalg.lstsq(P, G, rcond=None)
    M = M.T
    pred = P @ M.T
    lat0 = math.radians(G[:, 1].mean())
    res = [math.hypot((a[0] - b[0]) * 111320 * math.cos(lat0), (a[1] - b[1]) * 110540)
           for a, b in zip(pred, G)]
    return M, res


def to_lonlat(M: np.ndarray, pts) -> list[list[float]]:
    return [[round(float(v), 6) for v in M @ np.array([x, y, 1.0])] for x, y in pts]


def metres_per_px(M: np.ndarray, lat: float) -> float:
    dx = M[:, 0]
    return math.hypot(dx[0] * 111320 * math.cos(math.radians(lat)), dx[1] * 110540)


def _cost(mask: np.ndarray, thick: int) -> np.ndarray:
    heavy = nd.binary_opening(mask, structure=np.ones((thick, thick)))
    c = np.full(mask.shape, 40.0)
    c[mask] = 6.0
    c[nd.binary_dilation(heavy, iterations=1)] = 1.0
    return c


def _route(cost: np.ndarray, a, b, margin: int = 40) -> list[tuple[int, int]]:
    (x0, y0), (x1, y1) = a, b
    lo_x, hi_x = max(min(x0, x1) - margin, 0), min(max(x0, x1) + margin, cost.shape[1] - 1)
    lo_y, hi_y = max(min(y0, y1) - margin, 0), min(max(y0, y1) + margin, cost.shape[0] - 1)
    sub = cost[lo_y:hi_y + 1, lo_x:hi_x + 1]
    h, w = sub.shape
    idx = np.arange(h * w).reshape(h, w)
    rows, cols, wts = [], [], []
    cols_u = {1: slice(0, w - 1), 0: slice(0, w), -1: slice(1, w)}
    cols_v = {1: slice(1, w), 0: slice(0, w), -1: slice(0, w - 1)}
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
        ys, ys2 = slice(0, h - dy), slice(dy, h)
        xs, xs2 = cols_u[dx], cols_v[dx]
        u = idx[ys, xs].ravel()
        v = idx[ys2, xs2].ravel()
        step = math.sqrt(dx * dx + dy * dy)
        wv = step * (sub[ys, xs].ravel() + sub[ys2, xs2].ravel()) / 2
        rows += [u, v]
        cols += [v, u]
        wts += [wv, wv]
    g = csr_matrix((np.concatenate(wts), (np.concatenate(rows), np.concatenate(cols))), shape=(h * w, h * w))
    s = (y0 - lo_y) * w + (x0 - lo_x)
    t = (y1 - lo_y) * w + (x1 - lo_x)
    _, pred = dijkstra(g, indices=s, return_predecessors=True)
    path, n = [], t
    while n != s and n >= 0:
        path.append((n % w + lo_x, n // w + lo_y))
        n = pred[n]
    path.append((x0, y0))
    return path[::-1]


def trace(mask: np.ndarray, waypoints, thick: int = 7) -> list[tuple[int, int]]:
    cost = _cost(mask, thick)
    out: list[tuple[int, int]] = []
    for a, b in zip(waypoints, waypoints[1:]):
        seg = _route(cost, tuple(a), tuple(b))
        out += seg if not out else seg[1:]
    return out


def simplify(path, tol: float = 3.0):
    pts = np.asarray(path, dtype=float)
    if len(pts) < 3:
        return pts.tolist()
    a, b = pts[0], pts[-1]
    ab = b - a
    n = np.hypot(*ab) or 1.0
    d = np.abs(ab[0] * (pts[:, 1] - a[1]) - ab[1] * (pts[:, 0] - a[0])) / n
    i = int(d.argmax())
    if d[i] <= tol:
        return [a.tolist(), b.tolist()]
    return simplify(pts[: i + 1], tol)[:-1] + simplify(pts[i:], tol)


def overlay(img_path: str, lines: dict, out_path: str, points=(), scale: float = 0.5):
    """Draw traced lines (pixel coords) over the plate for checking."""
    from PIL import ImageDraw
    im = Image.open(img_path).convert("RGB")
    d = ImageDraw.Draw(im)
    colours = [(220, 30, 30), (30, 90, 220), (20, 150, 60), (200, 120, 0), (150, 0, 150), (0, 170, 170)]
    for k, (name, pts) in enumerate(lines.items()):
        d.line([tuple(p) for p in pts], fill=colours[k % len(colours)], width=5)
    for x, y, label in points:
        d.ellipse([x - 9, y - 9, x + 9, y + 9], outline=(0, 160, 0), width=4)
        d.text((x + 12, y - 8), label, fill=(0, 120, 0))
    im.resize((int(im.width * scale), int(im.height * scale))).save(out_path)
