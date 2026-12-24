#!/usr/bin/env python3
"""Column descriptions come from the upstream SQL and cover every column.

- tools/columns.py reproduces DuckDB's renaming of a repeated alias
  (waterways: lock, lock_1, lock_2), on a fixture.
- Every column in each collection's table:columns has a non-empty description,
  and the list equals the schema measured in tools/stats/<layer>.json.
- Every measured column is explained by the vendored SQL in tools/upstream-sql,
  or by the fixed columns. A column the SQL does not explain fails the test, so
  a schema change upstream is reviewed before it publishes.

Run: python3 tests/test_columns.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from columns import describe, parse_sql  # noqa: E402

errors: list[str] = []

FIXTURE = """COPY (
  SELECT
    type,
    id,
    tags['lock']      AS lock,
    tags['lock_name'] AS lock,
    tags['lock_ref']  AS lock,
    tags['rapids:name'] AS 'rapids:name',
    split_multi(tags['name']) AS name,
    } AS bbox,
    geometry
  FROM raw
) TO 'x';"""
got = [a for a, _ in parse_sql(FIXTURE)]
if got != ["type", "id", "lock", "lock_1", "lock_2", "rapids:name", "name", "bbox", "geometry"]:
    errors.append(f"parse_sql fixture: {got}")

# DuckDB renames repeated aliases in order, so each renamed column must be
# described from its own expression: lock_1 is lock_name, lock_2 is lock_ref.
SCHEMA = [(a, "VARCHAR") for a in got]
described, _ = describe("waterways", FIXTURE, SCHEMA)
by_name = {c["name"]: c["description"] for c in described}
for col, tag in (("lock", "`lock`"), ("lock_1", "`lock_name`"), ("lock_2", "`lock_ref`")):
    if tag not in by_name.get(col, ""):
        errors.append(f"fixture {col}: description does not name {tag}: {by_name.get(col)!r}")

CFG = json.loads((ROOT / "tools" / "layers.json").read_text())["layers"]
for layer in CFG:
    stats = json.loads((ROOT / "tools" / "stats" / f"{layer}.json").read_text())
    coll = json.loads((ROOT / "catalog" / layer / "collection.json").read_text())
    cols = coll["table:columns"]
    if [c["name"] for c in cols] != [n for n, _ in stats["schema"]]:
        errors.append(f"{layer}: table:columns differ from the measured schema")
    for c in cols:
        if not c.get("description", "").strip():
            errors.append(f"{layer}.{c['name']}: no description")
    _, unexplained = describe(layer, (ROOT / "tools" / "upstream-sql" / f"{layer}.sql").read_text(),
                              [tuple(x) for x in stats["schema"]])
    if unexplained:
        errors.append(f"{layer}: columns the upstream SQL does not explain: {unexplained}")

if errors:
    print("\n".join(f"error  {e}" for e in errors))
    raise SystemExit(1)
print(f"OK: columns of {len(CFG)} layers described from the upstream SQL")
