"""Register one plate onto another drawn on the same base map (map plan, step 1).

Sketches in one official-history volume are printed from one Ordnance Survey
base, so roads, railways and village outlines coincide; only the overlays
(front lines, unit symbols) differ. Patches of the reference plate are matched
in the other plate by normalised cross-correlation (FFT), and an affine
transform other -> reference is fitted to the matched patch centres with
outlier rejection. Residuals are reported in pixels.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage as nd
from scipy.signal import fftconvolve


def _blur(mask: np.ndarray) -> np.ndarray:
    return nd.gaussian_filter(mask.astype(float), 2.0)


def match_patch(ref: np.ndarray, oth: np.ndarray, cx: int, cy: int,
                half: int = 220, search: int = 180, guess=(0, 0)):
    """Offset (dx, dy) such that ref patch at (cx, cy) best matches oth at
    (cx + dx, cy + dy). Returns (dx, dy, score)."""
    p = ref[cy - half:cy + half, cx - half:cx + half]
    gx, gy = guess
    y0, x0 = cy - half - search + gy, cx - half - search + gx
    w = oth[max(y0, 0):cy + half + search + gy, max(x0, 0):cx + half + search + gx]
    if p.shape != (2 * half, 2 * half) or min(w.shape) < 2 * half or p.std() == 0:
        return None
    p = (p - p.mean()) / p.std()
    num = fftconvolve(w, p[::-1, ::-1], mode="valid")
    ones = np.ones_like(p)
    s1 = fftconvolve(w, ones, mode="valid")
    s2 = fftconvolve(w * w, ones, mode="valid")
    n = p.size
    var = np.maximum(s2 - s1 * s1 / n, 1e-9)
    ncc = num / np.sqrt(var * n)
    iy, ix = np.unravel_index(int(ncc.argmax()), ncc.shape)
    dx = ix + max(x0, 0) - (cx - half)
    dy = iy + max(y0, 0) - (cy - half)
    return dx, dy, float(ncc.max())


def register(ref_mask: np.ndarray, oth_mask: np.ndarray, centres, min_score=0.25, guess=(0, 0)):
    """Fit oth -> ref affine. Returns (M 2x3, table of matches, residuals px)."""
    ref, oth = _blur(ref_mask), _blur(oth_mask)
    rows = []
    for cx, cy in centres:
        m = match_patch(ref, oth, cx, cy, guess=guess)
        if m and m[2] >= min_score:
            rows.append((cx, cy, cx + m[0], cy + m[1], m[2]))
    keep = list(range(len(rows)))
    for _ in range(3):
        A = np.array([[rows[i][2], rows[i][3], 1.0] for i in keep])
        B = np.array([[rows[i][0], rows[i][1]] for i in keep])
        M, *_ = np.linalg.lstsq(A, B, rcond=None)
        allA = np.array([[r[2], r[3], 1.0] for r in rows])
        res = np.hypot(*(allA @ M - np.array([[r[0], r[1]] for r in rows])).T)
        new = [i for i in range(len(rows)) if res[i] < max(6.0, 2.5 * np.median(res))]
        if new == keep:
            break
        keep = new
    return M.T, rows, res.tolist(), keep
