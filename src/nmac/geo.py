"""Measurements from drawn front lines (map plan, step 1).

All geometry is GeoJSON-style WGS84 [lon, lat]. Distances use a local
equirectangular projection around the attack: over a 20 km window the error is
well under 0.1%, far below the accuracy of a traced sketch map (about 50-100 m).

Measures, per sector row:
  width_km   length of the row's stretch of the start line
  depth_km   mean distance from points along that stretch to the line held
             at nightfall (0 where the nightfall line is the start line)
  depth_max  the largest such distance
  ordered_km distance from the stretch's midpoint to the nearest objective point
"""
from __future__ import annotations

import math
from typing import Sequence

LonLat = Sequence[float]
R_KM = 6371.0088


class Frame:
    """Local flat frame (km) centred on one point."""

    def __init__(self, lon0: float, lat0: float):
        self.lon0, self.lat0 = lon0, lat0
        self.kx = math.radians(1) * R_KM * math.cos(math.radians(lat0))
        self.ky = math.radians(1) * R_KM

    def xy(self, p: LonLat) -> tuple[float, float]:
        return ((p[0] - self.lon0) * self.kx, (p[1] - self.lat0) * self.ky)

    def lonlat(self, x: float, y: float) -> tuple[float, float]:
        return (self.lon0 + x / self.kx, self.lat0 + y / self.ky)


def frame_for(*lines: Sequence[LonLat]) -> Frame:
    pts = [p for line in lines for p in line]
    return Frame(sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def length_km(line: Sequence[LonLat], f: Frame | None = None) -> float:
    f = f or frame_for(line)
    xy = [f.xy(p) for p in line]
    return sum(math.dist(a, b) for a, b in zip(xy, xy[1:]))


def _dp(xy, tol):
    if len(xy) < 3:
        return list(xy)
    a, b = xy[0], xy[-1]
    i, dmax = 0, -1.0
    for k in range(1, len(xy) - 1):
        d = _seg_dist(xy[k], a, b)
        if d > dmax:
            i, dmax = k, d
    if dmax <= tol:
        return [a, b]
    return _dp(xy[: i + 1], tol)[:-1] + _dp(xy[i:], tol)


def smoothed_length_km(line: Sequence[LonLat], f: Frame | None = None, tol_km: float = 0.1) -> float:
    """Frontage: length after removing wiggles smaller than tol_km (trench
    traverses and tracing noise), so it matches frontages given in yards."""
    f = f or frame_for(line)
    xy = _dp([f.xy(p) for p in line], tol_km)
    return sum(math.dist(a, b) for a, b in zip(xy, xy[1:]))


def _seg_dist(p, a, b) -> float:
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2))
    return math.dist(p, (ax + t * dx, ay + t * dy))


def dist_to_line_km(p: LonLat, line: Sequence[LonLat], f: Frame) -> float:
    q = f.xy(p)
    xy = [f.xy(v) for v in line]
    return min(_seg_dist(q, a, b) for a, b in zip(xy, xy[1:]))


def resample(line: Sequence[LonLat], step_km: float, f: Frame) -> list[tuple[float, float]]:
    """Points every step_km along the line, ends included."""
    xy = [f.xy(p) for p in line]
    out = [xy[0]]
    carry = 0.0
    for a, b in zip(xy, xy[1:]):
        seg = math.dist(a, b)
        d = step_km - carry
        while d <= seg:
            t = d / seg
            out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
            d += step_km
        carry = (carry + seg) % step_km
    if math.dist(out[-1], xy[-1]) > 1e-9:
        out.append(xy[-1])
    return [f.lonlat(x, y) for x, y in out]


def midpoint(line: Sequence[LonLat], f: Frame) -> tuple[float, float]:
    half = length_km(line, f) / 2
    xy = [f.xy(p) for p in line]
    run = 0.0
    for a, b in zip(xy, xy[1:]):
        seg = math.dist(a, b)
        if run + seg >= half:
            t = (half - run) / seg if seg else 0.0
            return f.lonlat(a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
        run += seg
    return tuple(line[-1])


def _nearest_s(q, xy) -> float:
    """Arc-length position (km) of the point on polyline xy nearest to q."""
    best, best_s, run = None, 0.0, 0.0
    for a, b in zip(xy, xy[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L2 = dx * dx + dy * dy
        t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / L2))
        d = math.dist(q, (a[0] + t * dx, a[1] + t * dy))
        if best is None or d < best:
            best, best_s = d, run + t * math.sqrt(L2)
        run += math.sqrt(L2)
    return best_s


def clip_between(line: Sequence[LonLat], p: LonLat, q: LonLat, f: Frame | None = None) -> list[list[float]]:
    """The stretch of `line` between the points nearest to p and q, in line order.
    Used to cut one row's part out of a front line drawn across a whole battle."""
    f = f or frame_for(line)
    xy = [f.xy(v) for v in line]
    s0, s1 = sorted((_nearest_s(f.xy(p), xy), _nearest_s(f.xy(q), xy)))
    out, run = [], 0.0
    for a, b in zip(xy, xy[1:]):
        seg = math.dist(a, b)
        for s in (s0, s1):
            if run <= s <= run + seg and seg:
                t = (s - run) / seg
                pt = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
                if not out or math.dist(out[-1], pt) > 1e-9:
                    out.append(pt)
        if s0 < run + seg and run + seg < s1:
            out.append(b)
        run += seg
    if len(out) < 2:
        out = [f.xy(p), f.xy(q)] if not out else out + out
    return [list(f.lonlat(x, y)) for x, y in out]


def clip_by_rays(start: Sequence[LonLat], line: Sequence[LonLat], toward: LonLat,
                 f: Frame | None = None, step_km: float = 0.05,
                 max_km: float | None = None) -> list[list[float]] | None:
    """The stretch of `line` met by the depth rays from `start` (first to last
    hit, in line order). Fits a row's later line even when the front moved back
    several km; None when fewer than two rays hit."""
    f = f or frame_for(start, line)
    xy = [f.xy(v) for v in line]
    pts = [f.xy(p) for p in resample(start, step_km, f)]
    d = ray_depths(start, line, toward, f, step_km, max_km=max_km)
    tw = f.xy(toward)
    hits = []
    for i, (p, t) in enumerate(zip(pts, d)):
        if t is None:
            continue
        a, b = pts[max(i - 2, 0)], pts[min(i + 2, len(pts) - 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        n = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / n, tx / n
        if nx * (tw[0] - p[0]) + ny * (tw[1] - p[1]) < 0:
            nx, ny = -nx, -ny
        hits.append(_nearest_s((p[0] + t * nx, p[1] + t * ny), xy))
    if len(hits) < 2:
        return None
    lo, hi = min(hits), max(hits)
    run, a_pt, b_pt = 0.0, None, None
    for a, b in zip(xy, xy[1:]):
        seg = math.dist(a, b)
        for s, which in ((lo, "a"), (hi, "b")):
            if run <= s <= run + seg and seg:
                t = (s - run) / seg
                pt = f.lonlat(a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
                if which == "a" and a_pt is None:
                    a_pt = pt
                elif which == "b":
                    b_pt = pt
        run += seg
    return clip_between(line, a_pt, b_pt, f)


def _ray_hit(o, d, line_xy, back: float) -> float | None:
    """Smallest t >= -back with o + t*d on the polyline (d is a unit vector)."""
    best = None
    for a, b in zip(line_xy, line_xy[1:]):
        ex, ey = b[0] - a[0], b[1] - a[1]
        den = d[0] * ey - d[1] * ex
        if abs(den) < 1e-12:
            continue
        wx, wy = a[0] - o[0], a[1] - o[1]
        t = (wx * ey - wy * ex) / den
        u = (wx * d[1] - wy * d[0]) / den
        if -1e-9 <= u <= 1 + 1e-9 and t >= -back and (best is None or t < best):
            best = t
    return best


def ray_depths(start: Sequence[LonLat], target: Sequence[LonLat], toward: LonLat,
               f: Frame, step_km: float = 0.05, back_km: float = 0.03,
               max_km: float | None = None) -> list[float | None]:
    """For points every step_km along `start`, the distance forward (along the
    local normal pointing toward `toward`) to the first crossing of `target`.
    A target lying on the start line gives 0; a small negative tolerance
    (back_km) absorbs tracing noise. None where the ray misses the target, or
    meets it only beyond max_km (a stray hit on a far part of the line)."""
    pts = [f.xy(p) for p in resample(start, step_km, f)]
    tw = f.xy(toward)
    tgt = [f.xy(p) for p in target]
    out = []
    for i, p in enumerate(pts):
        a = pts[max(i - 2, 0)]
        b = pts[min(i + 2, len(pts) - 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        n = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / n, tx / n
        if nx * (tw[0] - p[0]) + ny * (tw[1] - p[1]) < 0:
            nx, ny = -nx, -ny
        t = _ray_hit(p, (nx, ny), tgt, back_km)
        if t is not None and max_km is not None and t > max_km:
            t = None
        out.append(None if t is None else max(t, 0.0))
    return out


def sector_measures(start: Sequence[LonLat], toward: LonLat, after: Sequence[LonLat] | None = None,
                    objective: Sequence[LonLat] | None = None, step_km: float = 0.05,
                    max_km: float | None = None) -> dict:
    """Width, depth gained and ordered depth for one row's stretch of start line.

    Depth and ordered depth are both mean forward distances (rays along the
    local normal toward the enemy) from the row's start line: to the line held
    at nightfall (`after`, drawn across the whole attack and running along the
    start line where nothing was gained) and to the ordered objective line.
    `*_cover` is the share of rays that met the target line.
    """
    f = frame_for(start, after or start, objective or start)
    out = {"width_km": round(smoothed_length_km(start, f), 3),
           "trace_km": round(length_km(start, f), 3)}
    for key, target in (("depth", after), ("ordered", objective)):
        if target is None:
            continue
        d = ray_depths(start, target, toward, f, step_km, max_km=max_km if key == "depth" else None)
        hit = [v for v in d if v is not None]
        out[f"{key}_cover"] = round(len(hit) / len(d), 2)
        if hit:
            out[f"{key}_km"] = round(sum(hit) / len(hit), 3)
            out[f"{key}_min_km"] = round(min(hit), 3)
            out[f"{key}_max_km"] = round(max(hit), 3)
    return out
