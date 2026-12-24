#!/usr/bin/env python3
"""Every collection publishes an items.parquet stac-geoparquet mirror of its items.

The asset must be registered with the collection-mirror role and the Parquet
media type. Where the file is on disk (the data_dir in catalog.publish.yaml, or
OSM_DATA_DIR during a sync) it must carry the stac-geoparquet columns
stac_version, assets, bbox and geometry, and hold one row per item JSON. In CI
(CI_LIGHT=1) the checkout has no data, so only the registration is checked.

Run: python3 tests/test_items_parquet.py
"""
from __future__ import annotations

import json
import os
import sys
from datetime import timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from publish import load_config  # noqa: E402

config = load_config()
CAT = ROOT / config["publish_dir"]
DATA = Path(os.environ.get("OSM_DATA_DIR") or (ROOT / config["data_dir"])).resolve()
LIGHT = os.environ.get("CI_LIGHT") == "1"
REQUIRED = {"stac_version", "assets", "bbox", "geometry", "id", "type"}

errors: list[str] = []
checked = 0


def iso(v):
    """A stac-geoparquet timestamp back to the item JSON's string form."""
    if v is None or isinstance(v, str):
        return v
    return v.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def bbox_list(b):
    if isinstance(b, dict):
        b = [b["xmin"], b["ymin"], b["xmax"], b["ymax"]]
    return [round(v, 6) for v in b]


for coll_path in sorted(CAT.glob("*/collection.json")):
    coll = json.loads(coll_path.read_text())
    layer = coll_path.parent.name
    mirrors = [a for a in coll["assets"].values() if "collection-mirror" in a.get("roles", [])]
    if len(mirrors) != 1:
        errors.append(f"{layer}: expected one collection-mirror asset, found {len(mirrors)}")
        continue
    m = mirrors[0]
    if m["href"] != "./items.parquet" or m.get("type") != "application/vnd.apache.parquet":
        errors.append(f"{layer}: mirror asset must be ./items.parquet typed application/vnd.apache.parquet")
    items = [lk for lk in coll["links"] if lk["rel"] == "item"]
    if not items:
        errors.append(f"{layer}: no item links, so the mirror mirrors nothing")
    f = DATA / layer / "items.parquet"
    if not f.exists():
        if not LIGHT:
            errors.append(f"{layer}: {f} is missing; run tools/make_catalog.py")
        continue
    import pyarrow.parquet as pq

    t = pq.read_table(f)
    if missing := REQUIRED - set(t.column_names):
        errors.append(f"{layer}: items.parquet lacks {sorted(missing)}")
    if t.num_rows != len(items):
        errors.append(f"{layer}: items.parquet has {t.num_rows} rows for {len(items)} item links")
    ids = set(t.column("id").to_pylist())
    want = {json.loads((coll_path.parent / lk["href"]).read_text())["id"] for lk in items}
    if ids != want:
        errors.append(f"{layer}: items.parquet ids {sorted(ids)} differ from the item JSON {sorted(want)}")
    # The mirror must carry this build's snapshot, not a previous one under
    # the same id: compare each row with its item JSON field by field.
    by_id = {}
    for lk in items:
        doc = json.loads((coll_path.parent / lk["href"]).read_text())
        by_id[doc["id"]] = doc
    for row in t.to_pylist():
        doc = by_id.get(row["id"])
        if doc is None:
            continue
        ra, da = row["assets"]["data"], doc["assets"]["data"]
        checks = {
            "data href": (ra["href"], da["href"]),
            "data file:checksum": (ra.get("file:checksum"), da["file:checksum"]),
            "data file:size": (ra.get("file:size"), da["file:size"]),
            "layercake:etag": (row.get("layercake:etag"), doc["properties"]["layercake:etag"]),
            "start_datetime": (iso(row.get("start_datetime")), doc["properties"]["start_datetime"]),
            "end_datetime": (iso(row.get("end_datetime")), doc["properties"]["end_datetime"]),
            "bbox": (bbox_list(row["bbox"]), [round(v, 6) for v in doc["bbox"]]),
            "updated": (iso(row.get("updated")), doc["properties"]["updated"]),
            "layercake:source_updated": (iso(row.get("layercake:source_updated")),
                                         doc["properties"]["layercake:source_updated"]),
            "table:row_count": (row.get("table:row_count"), doc["properties"]["table:row_count"]),
        }
        for what, (got, want) in checks.items():
            if got != want:
                errors.append(f"{layer}: items.parquet {what} is {got}, the item JSON says {want}")
    if m.get("file:checksum"):
        import hashlib
        if "1220" + hashlib.sha256(f.read_bytes()).hexdigest() != m["file:checksum"]:
            errors.append(f"{layer}: items.parquet does not match its file:checksum")
    checked += 1

if errors:
    print("\n".join(f"error  {e}" for e in errors))
    raise SystemExit(1)
print(f"OK: every collection registers items.parquet; {checked} files checked on disk")
