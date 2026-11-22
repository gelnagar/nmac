"""geo.py: widths and forward depths on synthetic lines."""
import math

from nmac import geo

LAT = 50.47
DLAT_1KM = 1 / 111.195          # degrees latitude per km
DLON_1KM = 1 / (111.195 * math.cos(math.radians(LAT)))


def ns_line(lon, lat0, km, n=11):
    return [[lon, lat0 + i * km * DLAT_1KM / (n - 1)] for i in range(n)]


START = ns_line(2.80, LAT, 2.0)
EAST = [2.90, LAT + 0.5 * 2.0 * DLAT_1KM]


def test_width_of_straight_line():
    m = geo.sector_measures(START, EAST)
    assert abs(m["width_km"] - 2.0) < 0.01


def test_parallel_line_one_km_forward():
    after = ns_line(2.80 + DLON_1KM, LAT - 0.01, 3.5)
    m = geo.sector_measures(START, EAST, after=after)
    assert abs(m["depth_km"] - 1.0) < 0.01
    assert m["depth_cover"] == 1.0


def test_no_gain_where_night_line_is_start_line():
    m = geo.sector_measures(START, EAST, after=START)
    assert m["depth_km"] < 0.01


def test_half_the_front_advanced():
    # north half advanced 1 km, south half stayed: mean about 0.5, max 1.0
    mid = LAT + 1.0 * DLAT_1KM
    after = [[2.80, LAT - 0.001], [2.80, mid], [2.80 + DLON_1KM, mid],
             [2.80 + DLON_1KM, LAT + 2.1 * DLAT_1KM]]
    m = geo.sector_measures(START, EAST, after=after)
    assert 0.4 < m["depth_km"] < 0.6
    assert abs(m["depth_max_km"] - 1.0) < 0.02
    assert m["depth_min_km"] < 0.01


def test_objective_line_partly_out_of_reach():
    obj = ns_line(2.80 + 3 * DLON_1KM, LAT + 1.0 * DLAT_1KM, 1.0)
    m = geo.sector_measures(START, EAST, objective=obj)
    assert abs(m["ordered_km"] - 3.0) < 0.02
    assert 0.4 < m["ordered_cover"] < 0.6


def test_width_ignores_small_wiggles():
    zig = [[2.80 + (0.03 if i % 2 else 0.0) * DLON_1KM, LAT + i * 0.1 * DLAT_1KM] for i in range(21)]
    m = geo.sector_measures(zig, EAST)
    assert abs(m["width_km"] - 2.0) < 0.02
    assert m["trace_km"] > m["width_km"]


def test_clip_between_takes_the_middle_stretch():
    line = ns_line(2.80, LAT, 4.0, n=41)
    a = [2.801, LAT + 1.0 * DLAT_1KM]
    b = [2.799, LAT + 2.5 * DLAT_1KM]
    part = geo.clip_between(line, b, a)  # order of p, q does not matter
    assert abs(geo.length_km(part) - 1.5) < 0.01
    assert part[0][1] < part[-1][1]       # keeps the line's direction


def test_frame_round_trip():
    f = geo.Frame(2.8, LAT)
    x, y = f.xy([2.85, 50.5])
    lon, lat = f.lonlat(x, y)
    assert abs(lon - 2.85) < 1e-12 and abs(lat - 50.5) < 1e-12


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print("ok  ", fn.__name__)
    print(f"{len(fns)} passed")
