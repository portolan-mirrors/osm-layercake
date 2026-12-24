#!/usr/bin/env python3
"""tools/sync.py decides what to rebuild from ETags, and drops a layer whose file moves mid-run.

Network calls are replaced by stubs, so this runs offline:

- probe() reports exactly the layers whose ETag differs from tools/stats, plus
  forced layers, and reports an upstream SQL commit change.
- probe() reports a layer whose HEAD fails, instead of treating it as unchanged.
- refresh_sql() refreshes macros.sql with the layers, and advances COMMIT last.
- rebuild() drops a layer when tools/measure.py raises Moved (the file was
  replaced while it was hashed) and when the ETag read before the overview
  build differs from the one the measurement saw, leaving no archive in
  staging; a tool failure on an unchanged file raises RebuildFailed.

Run: python3 tests/test_sync.py
"""
from __future__ import annotations

import json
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
changed, sql, failed = sync.probe({"settlements"})
if sorted(changed) != ["parks", "settlements"] or sql is not None or failed:
    errors.append(f"probe: changed={changed} sql={sql} failed={failed}")
sync.upstream_commit = lambda: "f" * 40
_, sql, _ = sync.probe(set())
if sql != "f" * 40:
    errors.append(f"probe did not report the new upstream commit: {sql}")
sync.upstream_commit = lambda: commit

# A HEAD that fails is a failure, not "unchanged", forced or not.


def dead_head(url: str) -> dict:
    if "pois" in url:
        raise OSError("connection refused")
    return fake_head(url)


measure.head = dead_head
changed, _, failed = sync.probe({"pois"})
if failed != ["pois"] or "pois" in changed:
    errors.append(f"probe hid a failed HEAD: changed={changed} failed={failed}")
measure.head = fake_head

# refresh_sql fetches macros.sql too, and advances COMMIT after every fetch.
with tempfile.TemporaryDirectory() as tmp:
    real_dir = sync.SQL_DIR
    sync.SQL_DIR = Path(tmp)
    for name in [*sync.LAYERS, "macros"]:
        (Path(tmp) / f"{name}.sql").write_text("same")
    (Path(tmp) / "COMMIT").write_text(commit + "\n")
    sync.fetch_sql = lambda c, name: "new macros" if name == "macros" else "same"
    if not sync.refresh_sql("e" * 40) or (Path(tmp) / "macros.sql").read_text() != "new macros":
        errors.append("refresh_sql missed a macro-only upstream change")

    def broken(c, name):
        if name == "wetlands":
            raise OSError("404")
        return "x"
    sync.fetch_sql = broken
    try:
        sync.refresh_sql("d" * 40)
    except OSError:
        pass
    if (Path(tmp) / "COMMIT").read_text().strip() != "e" * 40:
        errors.append("refresh_sql advanced COMMIT after a failed fetch")
    sync.SQL_DIR = real_dir


class Result:
    def __init__(self, code):
        self.returncode = code


def fake_overview(code=0):
    def run(cmd, stdout=None, **kw):
        # tools/overview.py <layer> <url> <out_dir>: writes <out_dir>/<layer>/overview.pmtiles
        layer, out = cmd[2], Path(cmd[4])
        (out / layer).mkdir(parents=True, exist_ok=True)
        (out / layer / "overview.pmtiles").write_bytes(b"PMTiles")
        if stdout is not None:
            stdout.write("{}")
        return Result(code)
    return run


def moved(layer):
    raise measure.Moved("replaced")


real_run = sync.subprocess.run
with tempfile.TemporaryDirectory() as tmp:
    staging = Path(tmp)
    sync.subprocess.run = fake_overview()
    measure.measure = moved
    if sync.rebuild("parks", staging, "1GB"):
        errors.append("rebuild kept a layer whose file moved during the hash")
    measure.measure = lambda layer: {"etag": "something-else"}
    if sync.rebuild("parks", staging, "1GB"):
        errors.append("rebuild kept a layer whose ETag moved during the overview build")
    if list(staging.rglob("*.pmtiles")):
        errors.append(f"a dropped layer left an archive in staging: {list(staging.rglob('*.pmtiles'))}")

    # A tool failure with the file unchanged is fatal, not a silent skip.
    sync.subprocess.run = fake_overview(code=1)
    try:
        sync.rebuild("parks", staging, "1GB")
        errors.append("an overview failure was swallowed")
    except sync.RebuildFailed:
        pass
    if list(staging.rglob("*.pmtiles")):
        errors.append("a failed overview left an archive in staging")

    # A successful layer is promoted into staging and its stats written, to a
    # temporary stats directory so the checkout is never touched.
    real_stats = sync.STATS
    sync.STATS = staging / "stats"
    sync.STATS.mkdir()
    sync.subprocess.run = fake_overview()
    want = fake_head("x/parks.parquet")["etag"]
    measure.measure = lambda layer: {"etag": want}
    if not sync.rebuild("parks", staging, "1GB") or not (staging / "parks" / "overview.pmtiles").is_file():
        errors.append("a successful rebuild did not promote its archive into staging")
    if [p.name for p in staging.iterdir() if p.name.startswith(".build-")]:
        errors.append("rebuild left its scratch directory in staging")
    written = json.loads((sync.STATS / "parks.json").read_text())
    if written.get("etag") != want or written.get("overview") != {}:
        errors.append(f"rebuild wrote the wrong stats: {written}")
    sync.STATS = real_stats
sync.subprocess.run = real_run

# A failed run restores only the generated files it owns: a hand-written
# AGENTS.md edited during the run survives, a new generated file is removed.
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for rel, text in (("catalog/parks/collection.json", "old"), ("catalog/parks/AGENTS.md", "guide"),
                      ("tools/stats/parks.json", "old stats"), ("catalog/parks/thumbnail.png", "png")):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)
    (root / "catalog/parks/thumbnail.png").chmod(0o644)
    snap = sync.snapshot(root)
    (root / "catalog/parks/collection.json").write_text("new")
    (root / "tools/stats/parks.json").write_text("new stats")
    (root / "catalog/parks/AGENTS.md").write_text("edited by hand during the run")
    (root / "catalog/parks/README.md").write_text("generated by the failed run")
    (root / "catalog/parks/thumbnail.png").chmod(0o600)  # as a private temp file leaves it
    (root / "tools/upstream-sql").mkdir(parents=True)
    (root / "tools/upstream-sql/NOTES.md").write_text("not generated")
    # parks has a dominant-kind style and no share style.
    (root / "catalog/parks/styles").mkdir(parents=True)
    (root / "catalog/parks/styles/share.json").write_text("someone else's")
    (root / "catalog/parks/styles/dominant-kind.json").write_text("generated by the failed run")
    sync.restore(snap, root)
    if not (root / "catalog/parks/styles/share.json").exists():
        errors.append("restore removed a style sync never generates for the layer")
    if (root / "catalog/parks/styles/dominant-kind.json").exists():
        errors.append("restore kept a style the failed run created")
    if (root / "catalog/parks/thumbnail.png").stat().st_mode & 0o777 != 0o644:
        errors.append("restore did not restore a thumbnail's permissions")
    if not (root / "tools/upstream-sql/NOTES.md").exists():
        errors.append("restore removed a file sync never generates")
    if (root / "catalog/parks/collection.json").read_text() != "old" or \
            (root / "tools/stats/parks.json").read_text() != "old stats":
        errors.append("restore did not put the generated files back")
    if (root / "catalog/parks/AGENTS.md").read_text() != "edited by hand during the run":
        errors.append("restore overwrote a hand-written file")
    if (root / "catalog/parks/README.md").exists():
        errors.append("restore kept a generated file the failed run created")

# A reused, non-empty staging tree is refused before anything is built.
with tempfile.TemporaryDirectory() as tmp:
    (Path(tmp) / "parks").mkdir()
    (Path(tmp) / "parks" / "overview.pmtiles").write_bytes(b"old")
    real_probe, real_argv = sync.probe, sys.argv
    sync.probe = lambda force: (["parks"], None, [])
    sys.argv = ["sync.py", "--staging", tmp]
    try:
        if sync.main() == 0:
            errors.append("sync ran in a non-empty staging tree")
    finally:
        sync.probe, sys.argv = real_probe, real_argv

if errors:
    print("\n".join(f"error  {e}" for e in errors))
    raise SystemExit(1)
print("OK: sync probes by ETag, reports failed probes, and drops layers that move mid-run")
