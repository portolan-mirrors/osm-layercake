#!/usr/bin/env python3
"""Build a feature-density overview PMTiles for one Layercake layer.

Layercake publishes no tiles, and planet-scale vector tiles of 700 million
buildings are out of scope for a link-in-place mirror. This builds a small
derived overview instead: a grid of square cells in longitude and latitude, one
polygon per cell that holds at least one feature, at four sizes for four zoom
bands. Each cell carries:

    n          features whose bounding-box centre is in the cell
    d          n per square kilometre of cell area
    yr         mean year of the features' last edit (the OSM `timestamp`)
    top, top_share   the most common class (tools/layers.json; unlisted values
                     pooled as `other`) and its fraction of n, or
    share      the fraction of n for which the layer's share expression holds

The grid is computed once at the finest size and rolled up exactly, because
every statistic is a sum. A tie for the most common class goes to the first
in alphabetical order, and cells are written in a fixed order, so the same
file always gives the same archive. Values of the class expression outside the layer's
`classes` list are pooled as `other` before the most common value is chosen,
so `top` takes a known set of values. `yr`, `top_share` and `share` are rounded
down, so a cell never crosses a style break its exact value has not reached.

    python3 tools/overview.py <layer> <parquet path or URL> <out_dir> [--memory 40GB]

Writes <out_dir>/<layer>/overview.pmtiles and prints a JSON summary (cell
counts per band, class totals, density quantiles for the style breaks) that
tools/make_catalog.py reads from tools/stats/<layer>.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
LAYERS = json.loads((ROOT / "tools" / "layers.json").read_text())["layers"]

# (cells per degree, minzoom, maxzoom). A tile at the band's top zoom spans
# about 45 cells on a side.
BANDS = [(0.5, 0, 2), (2, 3, 4), (8, 5, 6), (32, 7, 8)]
FINE = BANDS[-1][0]
R_KM = 6371.0088


def cell_area_km2(gy: int, per_deg: float) -> float:
    lat0 = math.radians(gy / per_deg)
    lat1 = math.radians((gy + 1) / per_deg)
    return R_KM ** 2 * math.radians(1 / per_deg) * abs(math.sin(lat1) - math.sin(lat0))


def quantiles(values: list[float]) -> dict[str, float]:
    """The 20/40/60/80/95th percentiles of a sorted list, to three significant figures."""
    def q(p: float) -> float:
        return values[min(len(values) - 1, int(p * len(values)))]
    return {str(p): float(f"{q(p):.3g}") for p in (0.2, 0.4, 0.6, 0.8, 0.95)}


def floor_to(x: float, step: float) -> float:
    """Round down, so a value never crosses a style break it has not reached."""
    return float(f"{math.floor(x / step + 1e-9) * step:.6g}")


def aggregate(con: duckdb.DuckDBPyConnection, ov: dict, src: str) -> None:
    # year() and dayofyear() of a TIMESTAMPTZ follow the session time zone.
    con.execute("SET TimeZone = 'UTC'")
    if "class" in ov:
        known = ", ".join("'" + c.replace("'", "''") + "'" for c in ov["classes"])
        cls = f"CASE WHEN ({ov['class']}) IN ({known}) THEN ({ov['class']}) ELSE 'other' END"
    else:
        cls = f"CASE WHEN ({ov['share']}) THEN 'yes' ELSE 'no' END"
    # Centre of the float32 bbox. Clamp so +180 and +90 fall in the last cell.
    con.execute(f"""
        CREATE TABLE fine AS
        SELECT least(floor((bbox.xmin + bbox.xmax) / 2 * {FINE}), {180 * FINE - 1})::INTEGER AS gx,
               least(floor((bbox.ymin + bbox.ymax) / 2 * {FINE}), {90 * FINE - 1})::INTEGER AS gy,
               {cls} AS cls,
               count(*)::BIGINT AS n,
               -- Exact integer quarter-days (1461 per Julian year), so the sums
               -- do not depend on aggregation order; divided only at the end.
               sum(year(timestamp)::BIGINT * 1461 + 4 * (dayofyear(timestamp) - 1))::HUGEINT AS yrsum
        FROM read_parquet('{src}')
        WHERE bbox IS NOT NULL AND bbox.xmin IS NOT NULL
        GROUP BY ALL
    """)


def band_rows(con, per_deg: float, batch: int = 100_000):
    """Yield one band's cells in (y, x) order, fetched in bounded batches."""
    f = int(FINE / per_deg)
    cur = con.execute(f"""
        WITH c AS (
            SELECT floor(gx / {f})::INTEGER AS x, floor(gy / {f})::INTEGER AS y, cls,
                   sum(n)::BIGINT AS n, sum(yrsum)::HUGEINT AS yrsum
            FROM fine GROUP BY ALL
        )
        SELECT x, y, sum(n)::BIGINT AS n, (sum(yrsum)::DOUBLE / 1461) / sum(n) AS yr,
               first(cls ORDER BY n DESC, cls) AS top, max(n)::DOUBLE / sum(n) AS top_share,
               coalesce(sum(n) FILTER (WHERE cls = 'yes'), 0)::DOUBLE / sum(n) AS share
        FROM c GROUP BY x, y
        ORDER BY y, x
    """)
    while rows := cur.fetchmany(batch):
        yield from rows


def band_features(con, per_deg: float, zmin: int, zmax: int, is_share: bool):
    """Yield one band's cell features, one at a time. Every attribute a style
    compares is rounded down, and the density quantiles are taken over the
    rounded values the tiles carry, so a cell sits in the class its tile value
    says."""
    for x, y, n, yr, top, top_share, share in band_rows(con, per_deg):
        w, s = x / per_deg, y / per_deg
        e, nn = (x + 1) / per_deg, (y + 1) / per_deg
        d = float(f"{n / cell_area_km2(y, per_deg):.3g}")
        props = {"n": int(n), "d": d, "yr": floor_to(yr, 0.1)}
        if is_share:
            props["share"] = floor_to(share, 0.001)
        else:
            props["top"] = top
            props["top_share"] = floor_to(top_share, 0.001)
        yield {"type": "Feature", "properties": props,
               "tippecanoe": {"minzoom": zmin, "maxzoom": zmax, "layer": "overview"},
               "geometry": {"type": "Polygon", "coordinates": [[[w, s], [e, s], [e, nn], [w, nn], [w, s]]]}}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("layer", choices=sorted(LAYERS))
    ap.add_argument("src")
    ap.add_argument("out_dir", type=Path)
    ap.add_argument("--memory", default="40GB")
    ap.add_argument("--threads", type=int, default=0)
    a = ap.parse_args()
    ov = LAYERS[a.layer]["overview"]
    is_share = "share" in ov

    with tempfile.TemporaryDirectory(dir=a.out_dir.parent if a.out_dir.parent.exists() else None) as tmp:
        con = duckdb.connect(str(Path(tmp) / "agg.duckdb"))
        con.execute(f"SET memory_limit = '{a.memory}'")
        con.execute(f"SET temp_directory = '{tmp}'")
        if a.threads:
            con.execute(f"SET threads = {a.threads}")
        con.execute("INSTALL httpfs; LOAD httpfs")
        aggregate(con, ov, a.src)
        total = con.execute("SELECT sum(n) FROM fine").fetchone()[0]
        classes = dict(con.execute("SELECT cls, sum(n)::BIGINT FROM fine GROUP BY 1 ORDER BY 2 DESC, 1").fetchall())

        geojsonl = Path(tmp) / "cells.geojsonl"
        summary = {"layer": a.layer, "features_gridded": int(total), "class_totals": classes, "bands": []}
        tops: dict[str, int] = {}
        with geojsonl.open("w") as fh:
            for per_deg, zmin, zmax in BANDS:
                band_tops: dict[str, int] = {}
                dens: list[float] = []
                for feat in band_features(con, per_deg, zmin, zmax, is_share):
                    if not is_share:
                        t = feat["properties"]["top"]
                        band_tops[t] = band_tops.get(t, 0) + 1
                    dens.append(feat["properties"]["d"])
                    fh.write(json.dumps(feat, separators=(",", ":")) + "\n")
                dens.sort()
                summary["bands"].append({"cell_degrees": 1 / per_deg, "minzoom": zmin, "maxzoom": zmax,
                                         "cells": len(dens), "top_counts": band_tops or None,
                                         "density_quantiles": quantiles(dens)})
                for k, v in band_tops.items():
                    tops[k] = tops.get(k, 0) + v
        summary["density_quantiles"] = summary["bands"][-1]["density_quantiles"]
        summary["top_cells"] = tops or None

        out = a.out_dir / a.layer
        out.mkdir(parents=True, exist_ok=True)
        pm = out / "overview.pmtiles"
        subprocess.run(["tippecanoe", "-q", "-f", "-o", str(pm), "-Z0", "-z8", "-l", "overview",
                        "--no-feature-limit", "--no-tile-size-limit", "--no-tiny-polygon-reduction",
                        "--no-line-simplification", "-n", f"{LAYERS[a.layer]['title']} density overview",
                        str(geojsonl)], check=True)
        data = pm.read_bytes()
        summary["pmtiles_bytes"] = len(data)
        summary["pmtiles_checksum"] = "1220" + hashlib.sha256(data).hexdigest()
    json.dump(summary, sys.stdout, indent=1)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
