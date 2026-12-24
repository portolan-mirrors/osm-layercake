#!/usr/bin/env python3
"""Offline tests for tools/measure.py: the ranged checksum and the ETag guard.

No network. `_range`, `head`, `footer` and the sidecar fetch are replaced with
stubs over an in-memory file, so the test runs in CI.
"""
from __future__ import annotations

import hashlib
import importlib
import io
import json
import random
import sys
import tempfile
import threading
import time
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import measure  # noqa: E402

errors: list[str] = []
DATA = random.Random(7).randbytes(10_007)
ETAG = "abc-3"


def fake_range(url, start, end, etag):
    # Out-of-order completion: the first range of every window finishes last,
    # so hashing in completion order would give a different digest.
    time.sleep(0.02 if start % (97 * 3) == 0 else random.random() / 500)
    if etag != ETAG:
        raise measure.Moved("412")
    return DATA[start:end + 1]


# 1. The digest equals sha256 of the bytes, with many more chunks than
#    futures in flight, a short final chunk, and out-of-order responses.
measure._range = fake_range
digest, size = measure.sha256_url("u", len(DATA), ETAG, chunk=97, workers=3)
if digest != hashlib.sha256(DATA).hexdigest() or size != len(DATA):
    errors.append("sha256_url digest differs from sha256 of the bytes")

# 2. A 412 from a range request becomes Moved.
try:
    measure.sha256_url("u", len(DATA), "stale", chunk=97, workers=3)
    errors.append("sha256_url accepted a stale ETag")
except measure.Moved:
    pass

# 3. _range turns HTTP 412 into Moved, without retrying.
calls = []


def urlopen_412(req, timeout=0):
    calls.append(req)
    raise urllib.error.HTTPError(req.full_url, 412, "Precondition Failed", {}, io.BytesIO())


real_urlopen = measure.urllib.request.urlopen
m2 = importlib.reload(measure)
m2.urllib.request.urlopen = urlopen_412
try:
    m2._range("https://x/y.parquet", 0, 9, ETAG)
    errors.append("_range accepted a 412")
except m2.Moved:
    if len(calls) != 1:
        errors.append(f"_range retried a 412 ({len(calls)} calls)")
m2.urllib.request.urlopen = real_urlopen

# 4. measure() refuses when the ETag moves between the first and last HEAD.
heads = {"n": 0}
lock = threading.Lock()


def fake_head(url):
    with lock:
        heads["n"] += 1
        n = heads["n"]
    if url.endswith(".description.json"):
        return {"etag": "d1", "last_modified": "2026-12-13T00:00:00Z", "size": 10}
    etag = ETAG if n == 1 else "moved-3"
    return {"etag": etag, "last_modified": "2026-12-13T00:00:00Z", "size": len(DATA)}


class Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


m2.head = fake_head
m2.sha256_url = lambda url, size, etag: (hashlib.sha256(DATA).hexdigest(), size)
m2.footer = lambda url: {"row_count": 5, "row_groups": 1, "schema": [], "geo": {},
                         "edited_min": "x", "edited_max": "y"}
m2.urllib.request.urlopen = lambda req, timeout=0: Resp(json.dumps({"rows": 5}).encode())
try:
    m2.measure("parks")
    errors.append("measure() accepted an ETag that moved during the measurement")
except m2.Moved:
    pass

# 5. A sidecar whose row count disagrees with the footer is refused too.
m2.head = lambda url: {"etag": ETAG, "last_modified": "2026-12-13T00:00:00Z", "size": len(DATA)}
m2.urllib.request.urlopen = lambda req, timeout=0: Resp(json.dumps({"rows": 6}).encode())
try:
    m2.measure("parks")
    errors.append("measure() accepted a sidecar with a different row count")
except m2.Moved:
    pass
m2.urllib.request.urlopen = real_urlopen

# 6. footer() counts row groups, not files, on a real multi-row-group file.
import duckdb  # noqa: E402

real_footer = importlib.reload(measure).footer
with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp) / "f.parquet"
    con = duckdb.connect()
    con.execute(f"""COPY (SELECT range AS id, TIMESTAMPTZ '2020-01-01' + to_seconds(range) AS timestamp
                    FROM range(100000)) TO '{p}' (FORMAT parquet, ROW_GROUP_SIZE 10000)""")
    meta = real_footer(str(p))
    if meta["row_groups"] != 10 or meta["row_count"] != 100000:
        errors.append(f"footer() read {meta['row_groups']} row groups and {meta['row_count']} rows, want 10 and 100000")

# 7. main(): without --overview the previous overview is kept only when the
#    ETag is unchanged, and nothing is written (or hashed) otherwise.
m3 = importlib.reload(measure)
with tempfile.TemporaryDirectory() as tmp:
    m3.STATS = Path(tmp)
    prev = {"etag": ETAG, "overview": {"pmtiles_checksum": "old"}}
    (Path(tmp) / "parks.json").write_text(json.dumps(prev))
    hashed = []
    m3.measure = lambda layer: hashed.append(layer) or {"etag": m3.head("x")["etag"], "row_count": 1, "size": 1}
    real_argv = sys.argv

    def main_with(etag, args=()):
        m3.head = lambda url: {"etag": etag, "last_modified": "x", "size": 1}
        sys.argv = ["measure.py", "parks", *args]
        try:
            return m3.main()
        finally:
            sys.argv = real_argv

    if main_with(ETAG) != 0 or json.loads((Path(tmp) / "parks.json").read_text())["overview"] != prev["overview"]:
        errors.append("main() did not keep the overview for an unchanged ETag")
    hashed.clear()
    before = (Path(tmp) / "parks.json").read_text()
    if main_with("new-1") == 0:
        errors.append("main() accepted a changed ETag without --overview")
    if hashed or (Path(tmp) / "parks.json").read_text() != before:
        errors.append("main() hashed or wrote stats for a changed ETag without --overview")
    (Path(tmp) / "parks.json").write_text(json.dumps({"etag": ETAG}))
    if main_with(ETAG) == 0:
        errors.append("main() accepted a stats file with no overview")
    hashed.clear()
    if main_with(ETAG, ["--overview", str(Path(tmp) / "no-such.json")]) == 0 or hashed:
        errors.append("main() measured before reading a missing --overview file")
    bad = Path(tmp) / "null.json"
    bad.write_text("null")
    if main_with(ETAG, ["--overview", str(bad)]) == 0 or hashed:
        errors.append("main() accepted an --overview file that is not a summary")
    q = {"0.2": 1, "0.4": 2, "0.6": 3, "0.8": 4, "0.95": 5}
    band = {"cell_degrees": 2.0, "minzoom": 0, "maxzoom": 2, "cells": 3, "density_quantiles": q}
    full = {"layer": "parks", "pmtiles_checksum": "1220" + "0" * 64, "pmtiles_bytes": 10,
            "features_gridded": 5, "class_totals": {"park": 4, "other": 1}, "density_quantiles": q,
            "bands": [band]}
    broken_cases = [
        {"pmtiles_checksum": "new"}, {**full, "layer": "highways"}, {**full, "bands": []},
        {**full, "pmtiles_checksum": "1220" + "z" * 64}, {**full, "pmtiles_bytes": True},
        {**full, "class_totals": {}}, {**full, "class_totals": {"park": 4}},
        {**full, "density_quantiles": {**q, "0.2": None}},
        {**full, "bands": [{**band, "density_quantiles": {}}]},
    ] + [{**full, "bands": [{k: v for k, v in band.items() if k != drop}]}
         for drop in ("minzoom", "maxzoom", "cells", "cell_degrees")]
    for broken in broken_cases:
        p = Path(tmp) / "partial.json"
        p.write_text(json.dumps(broken))
        before = (Path(tmp) / "parks.json").read_text()
        hashed.clear()
        if main_with(ETAG, ["--overview", str(p)]) == 0 or hashed or \
                (Path(tmp) / "parks.json").read_text() != before:
            errors.append(f"main() accepted an unusable --overview: {json.dumps(broken)[:160]}")
    ov = Path(tmp) / "ov.json"
    ov.write_text(json.dumps(full))
    if main_with("new-1", ["--overview", str(ov)]) != 0 or \
            json.loads((Path(tmp) / "parks.json").read_text())["overview"] != full:
        errors.append("main() did not take the overview passed with --overview")

for e in errors:
    print(f"error  {e}")
if errors:
    sys.exit(1)
print("OK: ranged checksum, ETag guards and row-group count hold")
