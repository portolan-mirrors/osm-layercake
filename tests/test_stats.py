#!/usr/bin/env python3
"""The generated catalog agrees with the measurements it was generated from.

For each layer in tools/layers.json: a collection exists, and its row count,
file size, checksum, ETag, extents and `updated` equal tools/stats/<layer>.json.
The item agrees with the collection. The README states the same row count.
Catches a hand edit of generated output and a stats file that was refreshed
without regenerating the catalog.

Run: python3 tests/test_stats.py
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CAT = ROOT / "catalog"
CFG = json.loads((ROOT / "tools" / "layers.json").read_text())["layers"]

errors: list[str] = []
root = json.loads((CAT / "catalog.json").read_text())
children = {lk["href"].split("/")[1] for lk in root["links"] if lk["rel"] == "child"}
if children != set(CFG):
    errors.append(f"root children {sorted(children)} differ from tools/layers.json {sorted(CFG)}")
for layer in CFG:
    s = json.loads((ROOT / "tools" / "stats" / f"{layer}.json").read_text())
    c = json.loads((CAT / layer / "collection.json").read_text())
    d = c["assets"]["data"]
    pairs = {
        "table:row_count": (c["table:row_count"], s["row_count"]),
        "data file:size": (d["file:size"], s["size"]),
        "data file:checksum": (d["file:checksum"], s["checksum"]),
        "layercake:etag": (c["layercake:etag"], s["etag"]),
        "updated": (c["updated"], s["measured"]),
        "temporal extent": (c["extent"]["temporal"]["interval"][0], [s["edited_min"], s["edited_max"]]),
        "overview file:checksum": (c["assets"]["overview"]["file:checksum"], s["overview"]["pmtiles_checksum"]),
    }
    for what, (got, want) in pairs.items():
        if got != want:
            errors.append(f"{layer}: {what} is {got}, stats say {want}")
    item = json.loads((CAT / layer / f"{layer}-current" / f"{layer}-current.json").read_text())
    if item["assets"]["data"]["file:checksum"] != d["file:checksum"]:
        errors.append(f"{layer}: item and collection checksums differ")
    if f"| Rows | {s['row_count']:,} |" not in (CAT / layer / "README.md").read_text():
        errors.append(f"{layer}: README row count is not the measured one; run tools/make_catalog.py")
if root["updated"] != max(json.loads((CAT / x / "collection.json").read_text())["updated"] for x in CFG):
    errors.append("root updated is not the newest collection updated")

if errors:
    print("\n".join(f"error  {e}" for e in errors))
    raise SystemExit(1)
print(f"OK: {len(CFG)} collections match their measurements")
