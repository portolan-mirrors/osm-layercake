#!/usr/bin/env python3
"""Offline test of the overview grid in tools/overview.py on a tiny fixture.

Checks cell assignment across a fine-cell edge, the exact roll-up to coarser
bands, weighted mean edit years, the dominant class and its share, the
completeness share, and that rows with no bbox are skipped.
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import overview  # noqa: E402

errors: list[str] = []

# 1/32 degree = 0.03125. Points at x 0.030 and 0.032 straddle a fine edge
# but share every coarser cell (1/8, 1/2 and 2 degrees).
ROWS = [
    # x, y, kind, timestamp
    (0.030, 0.010, "a", "2020-01-01"),
    (0.030, 0.010, "a", "2022-01-01"),
    (0.032, 0.010, "a", "2021-01-01"),
    (0.032, 0.010, "b", "2019-01-01"),
    (0.032, 0.010, "zzz", "2019-01-01"),   # not a listed class: pooled as other
    (10.0, -10.0, "b", "2023-12-20"),      # a lone cell east and south: (y, x) order differs from (x, y)
]

with tempfile.TemporaryDirectory() as tmp:
    src = Path(tmp) / "fixture.parquet"
    con = duckdb.connect()
    values = ", ".join(
        f"({x}, {y}, '{k}', TIMESTAMPTZ '{t} 00:00:00+00')" for x, y, k, t in ROWS)
    con.execute(f"""
        COPY (
          SELECT {{'xmin': x::FLOAT, 'ymin': y::FLOAT, 'xmax': x::FLOAT, 'ymax': y::FLOAT}} AS bbox,
                 kind, timestamp FROM (VALUES {values}) v(x, y, kind, timestamp)
          UNION ALL SELECT NULL, 'a', TIMESTAMPTZ '2020-01-01 00:00:00+00'
        ) TO '{src}' (FORMAT parquet)""")

    def bands(ov: dict, is_share: bool) -> dict:
        c = duckdb.connect()
        overview.aggregate(c, ov, str(src))
        return {b[0]: list(overview.band_features(c, *b, is_share)) for b in overview.BANDS}

    got = bands({"class": "kind", "classes": ["a", "b"]}, False)

    def cell(per_deg, lon, lat):
        for f in got_now[per_deg]:
            ring = f["geometry"]["coordinates"][0]
            if ring[0][0] <= lon < ring[1][0] and ring[0][1] <= lat < ring[2][1]:
                return f["properties"]
        return None

    got_now = got
    left, right = cell(32, 0.030, 0.010), cell(32, 0.032, 0.010)
    if not left or left["n"] != 2 or not right or right["n"] != 3:
        errors.append(f"fine cells either side of 0.03125: {left} {right}")
    total = sum(f["properties"]["n"] for f in got[32])
    if total != 6:
        errors.append(f"fine band holds {total} features, want 6 (the NULL bbox row skipped)")
    for per_deg in (8, 2, 0.5):
        c = cell(per_deg, 0.031, 0.010)
        if not c or c["n"] != 5:
            errors.append(f"band {per_deg}: the two fine cells did not roll up to n=5: {c}")
            continue
        if c["top"] != "a" or c["top_share"] != 0.6:
            errors.append(f"band {per_deg}: top {c['top']} share {c['top_share']}, want a 0.6")
        if c["yr"] != 2020.2:
            errors.append(f"band {per_deg}: mean year {c['yr']}, want 2020.2")
        if abs(c["d"] - 5 / overview.cell_area_km2(0, per_deg)) > 0.01 * c["d"]:
            errors.append(f"band {per_deg}: density {c['d']} is not n per km2")
    # The right fine cell holds one each of a, b and other (zzz pooled): a
    # three-way tie, which goes to the first name.
    r = cell(32, 0.032, 0.010)
    if not r or r["top"] != "a" or r["top_share"] != 0.333:
        errors.append(f"three-way tie not broken alphabetically: {r}")
    # Cells come out ordered by latitude, then longitude.
    keys = [(f["geometry"]["coordinates"][0][0][1], f["geometry"]["coordinates"][0][0][0]) for f in got[32]]
    if keys != sorted(keys):
        errors.append(f"fine cells are not in (y, x) order: {keys}")
    lone = cell(32, 10.0, -10.0)
    # 2023-12-20 is day 354: 2023 + 353/365.25 = 2023.966, rounded down to
    # 2023.9 so it stays below a 2024 style break.
    if not lone or lone["yr"] != 2023.9:
        errors.append(f"edit year rounded across a break: {lone}")

    # A batch smaller than the band still yields every cell exactly once, in order.
    c2 = duckdb.connect()
    overview.aggregate(c2, {"class": "kind", "classes": ["a", "b"]}, str(src))
    small = [(r[0], r[1]) for r in overview.band_rows(c2, 32, batch=2)]
    if small != [(320, -320), (0, 0), (1, 0)]:
        errors.append(f"band_rows with batch=2 gave {small}")

    got_now = bands({"share": "kind = 'a'"}, True)
    c = cell(2, 0.031, 0.010)
    if not c or c["share"] != 0.6 or "top" in c:
        errors.append(f"share mode: {c}")

# The edit year is computed in UTC whatever the session's time zone: midnight
# 1 January UTC is still 31 December west of Greenwich.
c = duckdb.connect()
c.execute("SET TimeZone = 'America/Los_Angeles'")
with tempfile.TemporaryDirectory() as tmp:
    src = Path(tmp) / "tz.parquet"
    c.execute(f"""COPY (SELECT {{'xmin': 1::FLOAT, 'ymin': 1::FLOAT, 'xmax': 1::FLOAT, 'ymax': 1::FLOAT}} AS bbox,
                  'a' AS kind, TIMESTAMPTZ '2020-01-01 00:00:00+00' AS timestamp) TO '{src}' (FORMAT parquet)""")
    overview.aggregate(c, {"class": "kind", "classes": ["a"]}, str(src))
    yr = next(overview.band_features(c, *overview.BANDS[0], False))["properties"]["yr"]
    if yr != 2020.0:
        errors.append(f"edit year depends on the session time zone: {yr}")

if overview.floor_to(0.19999, 0.001) != 0.199 or overview.floor_to(0.2, 0.001) != 0.2:
    errors.append("floor_to rounds across a break")

for e in errors:
    print(f"error  {e}")
if errors:
    sys.exit(1)
print("OK: overview grid assigns, rolls up and rounds down as documented")
