#!/usr/bin/env python3
"""tools/sync.py decides what to rebuild from ETags, and drops a layer whose file moves mid-run.

Network calls are replaced by stubs, so this runs offline:

- probe() reports exactly the layers whose ETag differs from tools/stats, plus
  forced layers, and reports an upstream SQL commit change.
- rebuild() drops a layer when tools/measure.py raises Moved (the file was
  replaced while it was hashed) and when the ETag read before the overview
  build differs from the one the measurement saw.

Run: python3 tests/test_sync.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import measure  # noqa: E402
import sync  # noqa: E402

errors: list[str] = []
etags = {layer: json.loads((ROOT / "tools" / "stats" / f"{layer}.json").read_text())["etag"]
         for layer in sync.LAYERS}
commit = (ROOT / "tools" / "upstream-sql" / "COMMIT").read_text().strip()


def fake_head(url: str) -> dict:
    layer = url.rsplit("/", 1)[1].split(".")[0]
    e = etags[layer] + ("-new" if layer == "parks" else "")
    return {"etag": e, "last_modified": "2026-12-13T15:24:22Z", "size": 1}


measure.head = fake_head
sync.upstream_commit = lambda: commit
changed, sql = sync.probe({"settlements"})
if sorted(changed) != ["parks", "settlements"] or sql is not None:
    errors.append(f"probe: changed={changed} sql={sql}")
sync.upstream_commit = lambda: "f" * 40
_, sql = sync.probe(set())
if sql != "f" * 40:
    errors.append(f"probe did not report the new upstream commit: {sql}")


class Done:
    returncode = 0


def fake_run(cmd, stdout=None, **kw):
    if stdout is not None:
        stdout.write("{}")
    return Done()


sync.subprocess.run = fake_run


def moved(layer, local):
    raise measure.Moved("replaced")


with tempfile.TemporaryDirectory() as tmp:
    measure.measure = moved
    if sync.rebuild("parks", Path(tmp), "1GB"):
        errors.append("rebuild kept a layer whose file moved during the hash")
    measure.measure = lambda layer, local: {"etag": "something-else"}
    if sync.rebuild("parks", Path(tmp), "1GB"):
        errors.append("rebuild kept a layer whose ETag moved during the overview build")
sync.subprocess.run = subprocess.run

if errors:
    print("\n".join(f"error  {e}" for e in errors))
    raise SystemExit(1)
print("OK: sync probes by ETag and drops layers that move mid-run")
