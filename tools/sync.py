#!/usr/bin/env python3
"""Keep the catalog in step with Layercake. Run by .github/workflows/sync.yml.

Layercake overwrites `<layer>.parquet` at data.openstreetmap.us in place when it
rebuilds, so the change signal is the file's ETag. The probe is nine HEAD
requests and one GitHub API call; most days it finds nothing and the run ends.

    probe    HEAD each layer and compare its ETag with tools/stats/<layer>.json.
             Read the head commit of osmus/layercake and compare it with
             tools/upstream-sql/COMMIT.
    rebuild  for each changed layer: build the density overview from the
             remote file (tools/overview.py), then measure the file
             (tools/measure.py: sha256 of the full bytes, footer, schema,
             extents). The ETag is read before the overview and checked again
             by the measurement; if it moved, the layer is dropped from this
             run and the next run retries it.
    sql      when the upstream SQL changed, refresh tools/upstream-sql, so the
             column descriptions follow it.
    catalog  regenerate every collection (tools/make_catalog.py), render the
             changed layers' thumbnails when chiitiler is running, and run the
             gates (tests/run_all.py).

A HEAD that fails after its retries fails the run, so an outage is reported
rather than read as "unchanged". A tool failure other than the file moving
fails the run too. A failed run restores the generated files it rewrote (see
OWNED), so the next probe still sees the layer as due, and removes its staging
tree. The staging tree must start empty: it is exactly the run's upload set.

Outputs, for the workflow (GITHUB_OUTPUT):

    changed      probe | true | false   (probe: --probe-only found work)
    layers       comma-separated layers rebuilt
    changed_dir  the staging tree to upload: rebuilt overview.pmtiles and
                 every items.parquet

--dry-run and --probe-only print what is due and build nothing.

    python3 tools/sync.py --probe-only
    python3 tools/sync.py [--force-layers a,b] [--dry-run] [--staging DIR]
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import measure  # noqa: E402
from style_keys import style_keys  # noqa: E402

CFG = json.loads((ROOT / "tools" / "layers.json").read_text())["layers"]
LAYERS = list(CFG)
SQL_DIR = ROOT / "tools" / "upstream-sql"
STATS = ROOT / "tools" / "stats"
PY = sys.executable


def output(**kv: str) -> None:
    path = os.environ.get("GITHUB_OUTPUT")
    for k, v in kv.items():
        print(f"{k}={v}")
        if path:
            with open(path, "a") as fh:
                fh.write(f"{k}={v}\n")


def upstream_commit() -> str:
    req = urllib.request.Request("https://api.github.com/repos/osmus/layercake/commits/main",
                                 headers={**measure.UA, "Accept": "application/vnd.github+json"})
    if tok := os.environ.get("GH_TOKEN"):
        req.add_header("Authorization", f"Bearer {tok}")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["sha"]


def probe(force: set[str]) -> tuple[list[str], str | None, list[str]]:
    """(layers due, new upstream SQL commit or None, layers that could not be probed)."""
    changed, failed = [], []
    for layer in LAYERS:
        path = STATS / f"{layer}.json"
        old = json.loads(path.read_text())["etag"] if path.exists() else None
        try:
            now = measure.head(f"{measure.BASE}/{layer}.parquet")["etag"]
        except Exception as exc:  # noqa: BLE001 - reported, and fails the run
            print(f"{layer}: probe failed after retries ({exc})", file=sys.stderr)
            failed.append(layer)
            continue
        why = "forced" if layer in force else ("new etag" if now != old else "")
        print(f"{layer}: {old} -> {now} {why}".rstrip(), file=sys.stderr)
        if why:
            changed.append(layer)
    commit = upstream_commit()
    have = (SQL_DIR / "COMMIT").read_text().strip()
    sql_change = commit if commit != have else None
    if sql_change:
        print(f"upstream SQL: {have[:7]} -> {commit[:7]}", file=sys.stderr)
    return changed, sql_change, failed


def fetch_sql(commit: str, name: str) -> str:
    url = f"https://raw.githubusercontent.com/osmus/layercake/{commit}/sql/{name}.sql"
    with urllib.request.urlopen(urllib.request.Request(url, headers=measure.UA), timeout=60) as r:
        return r.read().decode()


def refresh_sql(commit: str) -> bool:
    """Fetch every vendored sql/*.sql (the layers and macros.sql) at commit,
    and only then advance COMMIT. True when any file changed."""
    texts = {name: fetch_sql(commit, name) for name in [*LAYERS, "macros"]}
    changed = False
    for name, text in texts.items():
        path = SQL_DIR / f"{name}.sql"
        if not path.exists() or path.read_text() != text:
            path.write_text(text)
            changed = True
    (SQL_DIR / "COMMIT").write_text(commit + "\n")
    return changed


class RebuildFailed(RuntimeError):
    """A tool failed for a reason other than the file moving. Fatal."""


def rebuild(layer: str, staging: Path, memory: str) -> bool:
    """Rebuild one layer's overview and measurements. False when the file moved
    mid-run (the next run retries); RebuildFailed when a tool failed.

    The overview is built in a scratch directory and promoted into staging only
    after the measurement confirms the same ETag, so a dropped layer leaves no
    archive behind for make_catalog.py or the upload to pick up."""
    url = f"{measure.BASE}/{layer}.parquet"
    etag0 = measure.head(url)["etag"]
    with tempfile.TemporaryDirectory(dir=staging, prefix=f".build-{layer}-") as tmp:
        summary = Path(tmp) / "overview.json"
        with summary.open("w") as fh:
            r = subprocess.run([PY, str(ROOT / "tools" / "overview.py"), layer, url, tmp,
                                "--memory", memory], stdout=fh)
        if r.returncode:
            # A moved file can break a read mid-scan; anything else is a bug.
            if measure.head(url)["etag"] != etag0:
                print(f"{layer}: ETag moved during the overview build; skipped", file=sys.stderr)
                return False
            raise RebuildFailed(f"{layer}: tools/overview.py exited {r.returncode}")
        try:
            stats = measure.measure(layer)
        except measure.Moved as exc:
            print(f"{layer}: {exc}; skipped, the next run retries", file=sys.stderr)
            return False
        if stats["etag"] != etag0:
            print(f"{layer}: ETag moved during the overview build; skipped", file=sys.stderr)
            return False
        stats["overview"] = json.loads(summary.read_text())
        (staging / layer).mkdir(parents=True, exist_ok=True)
        os.replace(Path(tmp) / layer / "overview.pmtiles", staging / layer / "overview.pmtiles")
    (STATS / f"{layer}.json").write_text(json.dumps(stats, indent=1) + "\n")
    return True


# The files a run writes in the checkout, and only those: generated by
# make_catalog.py, render_thumbnail.py, measure.py and refresh_sql(). They are
# restored when the run fails, so a failed gate leaves the old ETags in
# tools/stats and the next probe retries. Hand-written files (AGENTS.md) and
# anything else are never touched, so an edit made during a run survives.
def owned_paths() -> list[Path]:
    """Every path a run can write, named exactly: nothing else is restored."""
    out = [Path("catalog/catalog.json"), Path("catalog/README.md"), Path("tools/upstream-sql/COMMIT"),
           Path("tools/upstream-sql/macros.sql")]
    for layer in LAYERS:
        c = Path("catalog") / layer
        out += [c / "collection.json", c / "README.md", c / "thumbnail.png",
                c / f"{layer}-current" / f"{layer}-current.json",
                Path("tools/stats") / f"{layer}.json", Path("tools/upstream-sql") / f"{layer}.sql"]
        out += [c / "styles" / f"{name}.json" for name in style_keys(layer, CFG[layer]["overview"])]
    return out


def snapshot(root: Path = ROOT) -> dict[Path, tuple[bytes, int] | None]:
    """Contents and permission bits of every owned path; None when absent."""
    snap: dict[Path, tuple[bytes, int] | None] = {}
    for rel in owned_paths():
        p = root / rel
        snap[rel] = (p.read_bytes(), p.stat().st_mode & 0o7777) if p.is_file() else None
    return snap


def restore(snap: dict[Path, tuple[bytes, int] | None], root: Path = ROOT) -> None:
    for rel, saved in snap.items():
        path = root / rel
        if saved is None:
            if path.is_file():
                path.unlink()  # created by the failed run
            continue
        data, mode = saved
        if not path.is_file() or path.read_bytes() != data:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        os.chmod(path, mode)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe-only", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="probe and report, build nothing")
    ap.add_argument("--force-layers", default="")
    ap.add_argument("--staging", type=Path, default=None,
                    help="a new or empty directory for this run's uploads (default: a fresh temporary one)")
    ap.add_argument("--memory", default=os.environ.get("OSM_DUCKDB_MEMORY", "10GB"))
    ap.add_argument("--chiitiler-port", type=int, default=13601)
    a = ap.parse_args()
    force = {x.strip() for x in a.force_layers.split(",") if x.strip()}
    if unknown := force - set(LAYERS):
        raise SystemExit(f"unknown layers: {sorted(unknown)}")

    changed, sql_commit, failed = probe(force)
    if a.probe_only or a.dry_run:
        print(f"due: {changed or 'nothing'}; upstream SQL change: {sql_commit or 'none'}")
        output(changed="probe" if changed or sql_commit else "false", layers=",".join(changed))
    if failed:
        # Freshness cannot be established; fail so the workflow reports it.
        print(f"could not probe {', '.join(failed)}; failing the run", file=sys.stderr)
        return 1
    if a.probe_only or a.dry_run:
        return 0
    if not changed and not sql_commit:
        output(changed="false", layers="")
        return 0

    # The staging tree is this run's upload set and nothing else: rebuilt
    # overviews and the regenerated item mirrors. A reused tree could carry an
    # older archive into the upload, so it must start empty.
    if a.staging is None:
        a.staging = Path(tempfile.mkdtemp(prefix="osm-layercake-sync-"))
    # Absolute, so the changed_dir output names the tree that was checked and
    # built, whatever directory the uploader resolves relative paths against.
    a.staging = a.staging.resolve()
    if a.staging.exists() and any(a.staging.iterdir()):
        print(f"{a.staging} is not empty; give a new or empty staging directory", file=sys.stderr)
        return 2
    a.staging.mkdir(parents=True, exist_ok=True)
    snap = snapshot()
    try:
        done = run(changed, sql_commit, a)
    except BaseException:
        restore(snap)
        shutil.rmtree(a.staging, ignore_errors=True)
        print("the run failed; its generated files are restored and its staging tree removed",
              file=sys.stderr)
        raise
    if done is None:
        shutil.rmtree(a.staging, ignore_errors=True)
        output(changed="false", layers="")
        return 1
    output(changed="true", layers=",".join(done), changed_dir=str(a.staging))
    return 0


def run(changed: list[str], sql_commit: str | None, a) -> list[str] | None:
    if sql_commit:
        refresh_sql(sql_commit)
    done = [layer for layer in changed if rebuild(layer, a.staging, a.memory)]
    if not done and not sql_commit:
        print("every due layer moved mid-run; nothing to publish, the next run retries", file=sys.stderr)
        return None

    subprocess.run([PY, str(ROOT / "tools" / "make_catalog.py"), "--data-dir", str(a.staging)], check=True)
    if done:
        r = subprocess.run([PY, str(ROOT / "tools" / "render_thumbnail.py"), str(a.staging),
                            "--port", str(a.chiitiler_port), "--layers", ",".join(done)])
        if r.returncode:
            print("thumbnail render failed or was skipped; the previous images stay", file=sys.stderr)
        # The thumbnails' sizes and checksums go into collection.json.
        subprocess.run([PY, str(ROOT / "tools" / "make_catalog.py"), "--data-dir", str(a.staging)], check=True)
    # Unchanged layers' overviews are not in staging; tests/test_links.py
    # looks for them in data_dir, and CI sets CI_LIGHT because it has neither.
    env = {**os.environ, "OSM_DATA_DIR": str(a.staging)}
    subprocess.run([PY, str(ROOT / "tests" / "run_all.py")], check=True, env=env)
    return done


if __name__ == "__main__":
    raise SystemExit(main())
