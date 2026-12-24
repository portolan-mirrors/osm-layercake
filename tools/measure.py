#!/usr/bin/env python3
"""Measure one Layercake layer as published, and write tools/stats/<layer>.json.

Layercake overwrites each file in place when it rebuilds, so every number the
catalog states about a file (size, checksum, row count, schema, extents) is
measured here, from the bytes, and regenerated on each upstream rebuild:

* HEAD the file and its `.description.json` sidecar: ETag, Last-Modified, size.
* sha256 of the full file, streamed from the URL under If-Match on the
  ETag. A multipart ETag is not an MD5 of the file, so it cannot stand in
  for one. There is no local-copy shortcut: a copy's bytes cannot be tied to
  the ETag being recorded.
* The Parquet footer, read with DuckDB over HTTP range requests: row count,
  row groups, schema, the GeoParquet `geo` metadata (bbox, geometry types).
* The temporal extent from the row-group statistics of `timestamp`, with no
  scan of the column.
* The ETag again at the end. If it moved, the file was replaced while it was
  being read, the measurement is thrown away, and the next run retries.

    python3 tools/measure.py <layer> [--overview overview.json]

`--overview` merges the summary tools/overview.py printed for the same file.
Without it the previous overview is kept only when the ETag has not changed;
after a rebuild the command fails, because old tiles and style breaks would be
recorded against the new file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://data.openstreetmap.us/layercake"
STATS = ROOT / "tools" / "stats"
UA = {"User-Agent": "portolan-mirrors-osm-layercake-sync (+https://github.com/portolan-mirrors/osm-layercake)"}


class Moved(RuntimeError):
    """The upstream file changed while it was being measured."""


def head(url: str) -> dict:
    req = urllib.request.Request(url, method="HEAD", headers=UA)
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                h = r.headers
                return {
                    "etag": h["ETag"].strip('"'),
                    "last_modified": parsedate_to_datetime(h["Last-Modified"]).astimezone(timezone.utc)
                    .strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "size": int(h["Content-Length"]),
                }
        except Exception:  # noqa: BLE001 - retried, then raised
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)
    raise AssertionError("unreachable")


def _range(url: str, start: int, end: int, etag: str) -> bytes:
    hdr = {**UA, "Range": f"bytes={start}-{end}", "If-Match": f'"{etag}"'}
    for attempt in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=120) as r:
                data = r.read()
            if len(data) != end - start + 1:
                raise OSError(f"short read {len(data)} for {start}-{end}")
            return data
        except urllib.error.HTTPError as e:
            if e.code == 412:
                raise Moved(f"{url}: ETag no longer {etag}") from e
            if attempt == 5:
                raise
        except OSError:
            if attempt == 5:
                raise
        time.sleep(2 ** attempt)
    raise AssertionError("unreachable")


def sha256_url(url: str, size: int, etag: str, chunk: int = 64 << 20, workers: int = 8) -> tuple[str, int]:
    """sha256 of the whole file from parallel range requests, hashed in order.

    One HTTP stream from data.openstreetmap.us ran at about 11 MB/s on
    2026-12-24; eight ranges in flight are several times faster. Every range
    carries If-Match on the ETag, so a file replaced mid-read fails with 412
    instead of producing a checksum of two different files.
    """
    h = hashlib.sha256()
    starts = list(range(0, size, chunk))
    with ThreadPoolExecutor(workers) as pool:
        pending = {}
        nxt = 0
        for i, s in enumerate(starts):
            pending[i] = pool.submit(_range, url, s, min(s + chunk, size) - 1, etag)
            while len(pending) >= workers * 2 or (i == len(starts) - 1 and pending):
                h.update(pending.pop(nxt).result())
                nxt += 1
    return h.hexdigest(), size


def footer(url: str) -> dict:
    con = duckdb.connect()
    if "://" in url:
        con.execute("INSTALL httpfs; LOAD httpfs")
    rows, groups = con.execute(
        f"SELECT sum(num_rows)::BIGINT, sum(num_row_groups)::BIGINT FROM parquet_file_metadata('{url}')").fetchone()[0:2]
    schema = [(r[0], r[1]) for r in con.execute(f"DESCRIBE SELECT * FROM read_parquet('{url}')").fetchall()]
    kv = {k.decode() if isinstance(k, bytes) else k: bytes(v).decode() for k, v in con.execute(f"SELECT key, value FROM parquet_kv_metadata('{url}')").fetchall()}
    geo = json.loads(kv["geo"]) if "geo" in kv else {}
    tmin, tmax = con.execute(f"""
        SELECT min(TRY_CAST(stats_min AS TIMESTAMPTZ)), max(TRY_CAST(stats_max AS TIMESTAMPTZ))
        FROM parquet_metadata('{url}') WHERE path_in_schema = 'timestamp'
    """).fetchone()
    return {
        "row_count": int(rows), "row_groups": int(groups), "schema": schema, "geo": geo,
        "edited_min": tmin.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "edited_max": tmax.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def measure(layer: str) -> dict:
    url = f"{BASE}/{layer}.parquet"
    durl = f"{BASE}/{layer}.description.json"
    before = head(url)
    digest, size = sha256_url(url, before["size"], before["etag"])
    meta = footer(url)
    dbefore = head(durl)
    with urllib.request.urlopen(urllib.request.Request(durl, headers=UA), timeout=60) as r:
        dbytes = r.read()
    desc = json.loads(dbytes)
    after = head(url)
    if after["etag"] != before["etag"]:
        raise Moved(f"{url}: ETag moved from {before['etag']} to {after['etag']} during the measurement")
    if desc.get("rows") != meta["row_count"]:
        # The sidecar is written with the file; a mismatch means one of them
        # was replaced and the other not yet.
        raise Moved(f"{durl} says {desc.get('rows')} rows, the file has {meta['row_count']}")
    return {
        "layer": layer,
        "url": url,
        "etag": before["etag"],
        "last_modified": before["last_modified"],
        "size": size,
        "checksum": "1220" + digest,
        "description_json": {"url": durl, "etag": dbefore["etag"], "size": len(dbytes),
                             "checksum": "1220" + hashlib.sha256(dbytes).hexdigest()},
        "measured": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        **meta,
    }


QUANTILE_KEYS = ("0.2", "0.4", "0.6", "0.8", "0.95")


def _int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _num(v) -> bool:
    return (isinstance(v, (int, float)) and not isinstance(v, bool)) and math.isfinite(v)


def _quantiles(q) -> bool:
    return isinstance(q, dict) and set(q) == set(QUANTILE_KEYS) and all(_num(q[k]) and q[k] >= 0 for k in q)


def overview_problem(ov, layer: str) -> str | None:
    """Why ov is not a usable tools/overview.py summary for layer, or None.

    Checks every field tools/make_catalog.py reads, with its type, and that the
    counts are consistent with each other as tools/overview.py writes them."""
    if not isinstance(ov, dict):
        return "is not a tools/overview.py summary"
    if ov.get("layer") != layer:
        return f"is the summary for {ov.get('layer')!r}, not {layer!r}"
    if not (isinstance(ov.get("pmtiles_checksum"), str) and re.fullmatch(r"1220[0-9a-f]{64}", ov["pmtiles_checksum"])):
        return "has no sha256 multihash 'pmtiles_checksum'"
    if not (_int(ov.get("pmtiles_bytes")) and ov["pmtiles_bytes"] > 0):
        return "has no positive integer 'pmtiles_bytes'"
    if not (_int(ov.get("features_gridded")) and ov["features_gridded"] >= 0):
        return "has no integer 'features_gridded'"
    totals = ov.get("class_totals")
    if not (isinstance(totals, dict) and totals and all(isinstance(k, str) and _int(v) and v >= 0 for k, v in totals.items())):
        return "has no usable 'class_totals'"
    if sum(totals.values()) != ov["features_gridded"]:
        return "has class_totals that do not sum to features_gridded"
    if not _quantiles(ov.get("density_quantiles")):
        return "has no usable 'density_quantiles'"
    bands = ov.get("bands")
    if not (isinstance(bands, list) and bands):
        return "has no 'bands'"
    for i, band in enumerate(bands):
        if not (isinstance(band, dict) and _num(band.get("cell_degrees")) and band["cell_degrees"] > 0
                and _int(band.get("minzoom")) and _int(band.get("maxzoom")) and band["minzoom"] <= band["maxzoom"]
                and _int(band.get("cells")) and band["cells"] >= 0 and _quantiles(band.get("density_quantiles"))):
            return f"has an unusable band {i}"
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("layer")
    ap.add_argument("--overview", type=Path, help="summary JSON printed by tools/overview.py")
    a = ap.parse_args()
    old = STATS / f"{a.layer}.json"
    prev = json.loads(old.read_text()) if old.exists() else {}
    supplied = None
    if a.overview:
        # Read before the measurement, so a mistyped path fails at once.
        try:
            supplied = json.loads(a.overview.read_text())
        except (OSError, ValueError) as exc:
            print(f"{a.layer}: cannot read --overview {a.overview}: {exc}", file=sys.stderr)
            return 1
        if problem := overview_problem(supplied, a.layer):
            print(f"{a.layer}: --overview {a.overview} {problem}", file=sys.stderr)
            return 1
    else:
        # Checked before the full-file hash, which reads the whole file.
        if not prev.get("overview"):
            print(f"{a.layer}: tools/stats/{a.layer}.json has no overview; build one with "
                  "tools/overview.py and pass --overview", file=sys.stderr)
            return 1
        now = head(f"{BASE}/{a.layer}.parquet")["etag"]
        if prev.get("etag") != now:
            print(f"{a.layer}: the file changed since the last overview (ETag {prev.get('etag')} -> "
                  f"{now}); rebuild it with tools/overview.py and pass --overview", file=sys.stderr)
            return 1
    stats = measure(a.layer)
    if supplied is not None:
        stats["overview"] = supplied
    elif prev.get("etag") != stats["etag"]:
        print(f"{a.layer}: the file was replaced during the measurement; nothing written", file=sys.stderr)
        return 1
    else:
        stats["overview"] = prev["overview"]
    STATS.mkdir(parents=True, exist_ok=True)
    (STATS / f"{a.layer}.json").write_text(json.dumps(stats, indent=1) + "\n")
    print(f"{a.layer}: {stats['row_count']} rows, {stats['size']} bytes, etag {stats['etag']}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
