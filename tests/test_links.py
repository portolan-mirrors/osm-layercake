#!/usr/bin/env python3
"""Every relative link and asset href resolves to a file that exists.

This catches the most common hand-edit mistake: adding a child link before the
directory it points at exists. Dependency-free and offline, so it runs in
milliseconds on a clean checkout.

Every href must stay inside catalog/ and name a file that is published: a
non-hidden file in catalog/ (tools/publish.py), or a generated data file that
tools/upload_data.py admits, staged in OSM_DATA_DIR or data_dir. CI clones the
metadata and not the bytes, so CI_LIGHT=1 there skips only the existence check
of admitted data files; containment and publishability are always checked.

Run: python3 tests/test_links.py
"""
import json
import os
import posixpath
import sys
import tempfile
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from publish import is_publishable, load_config  # noqa: E402

config = load_config()
BASE = ROOT / config["publish_dir"]

errors: list[str] = []
skipped = 0

CI_LIGHT = os.environ.get("CI_LIGHT") == "1"

# Data files are staged outside catalog/ at the path they are published at:
# in OSM_DATA_DIR during a sync (only the rebuilt layers), then in data_dir
# from catalog.publish.yaml (every layer). Without CI_LIGHT, a data href that
# is not under catalog/ must be a regular file in one of them, and one that
# tools/upload_data.py would actually upload.
from upload_data import is_data_publishable  # noqa: E402

DATA_DIRS = [Path(p).resolve() for p in (os.environ.get("OSM_DATA_DIR"), ROOT / config["data_dir"]) if p]


def destination(path: Path, href: str, base: Path = BASE) -> tuple[Path | None, str]:
    """The catalog-relative key href publishes at, and how it is published:
    "catalog" (publish.py uploads it from catalog/), "data" (upload_data.py
    would upload it from a staging tree), or "" (nothing publishes it).

    The href is resolved as a URL path under the published prefix, not on the
    filesystem: a path that climbs above the catalog root is outside the
    prefix even if it would re-enter catalog/ on disk."""
    # Only the path names the object; a query or fragment cannot change it.
    target = urllib.parse.urlsplit(href).path
    if not target and href.startswith("?"):
        target = path.name  # "?v=1": a query-only reference is the document itself
    # Empty: "//" and the like. "//" inside: URL resolution keeps the empty
    # segment that normpath would collapse, so the two would disagree.
    if not target or "//" in target or target.endswith("/") or posixpath.basename(target) in (".", ".."):
        return None, ""  # a directory URL: the publisher writes no object there
    doc = path.relative_to(base).parent.as_posix()
    key = posixpath.normpath(posixpath.join(doc, target))
    if key == ".." or key.startswith("../") or key.startswith("/"):
        return None, ""  # above the published prefix
    rel = Path(key)
    if (base / rel).is_file() and is_publishable(rel):
        return rel, "catalog"
    if is_data_publishable(rel):
        return rel, "data"
    return rel, ""


def check_href(path: Path, href: str, what: str, data_ok: bool) -> None:
    """Containment and publishability always; the bytes of a staged data file
    only without CI_LIGHT, because CI has the metadata and not the data.
    Only assets and rel:pmtiles links may point at data (data_ok); a
    structural link must resolve to a published catalog file."""
    global checked, skipped
    rel, how = destination(path, href)
    if how == "data" and not data_ok:
        checked += 1
        errors.append(f"{path.relative_to(ROOT)}: {what} -> {href} is a data file, not a catalog document")
        return
    if how == "data" and CI_LIGHT:
        skipped += 1
        return
    checked += 1
    if how == "catalog" or (how == "data" and any((d / rel).is_file() for d in DATA_DIRS)):
        return
    errors.append(f"{path.relative_to(ROOT)}: {what} -> {href} "
                  + ("is outside catalog/" if rel is None else "is not a published file"))


def is_remote(href: str) -> bool:
    """A link with a scheme or an authority, or a bare fragment."""
    parts = urllib.parse.urlsplit(href)
    return bool(parts.scheme or parts.netloc) or href.startswith("#")



def stac_documents() -> list[Path]:
    """Every STAC object under the published directory."""
    out = []
    for path in sorted(BASE.rglob("*.json")):
        if any(part.startswith(".") for part in path.relative_to(BASE).parts):
            continue
        if path.name.endswith(".style.json") or "styles" in path.parts:
            continue
        try:
            doc = json.loads(path.read_text())
        except json.JSONDecodeError as exc:
            errors.append(f"{path.relative_to(ROOT)}: invalid JSON ({exc})")
            continue
        if isinstance(doc, dict) and doc.get("type") in {
            "Catalog", "Collection", "Feature"
        }:
            out.append(path)
    return out


documents = stac_documents()
checked = 0

for path in documents:
    doc = json.loads(path.read_text())

    for link in doc.get("links", []):
        href = link.get("href", "")
        if not href or is_remote(href):
            continue
        check_href(path, href, f"rel:{link.get('rel')}", data_ok=link.get("rel") == "pmtiles")

    for key, asset in (doc.get("assets") or {}).items():
        href = asset.get("href", "")
        if not href or is_remote(href):
            continue
        check_href(path, href, f"asset {key}", data_ok=True)

# The rules themselves, on a throwaway catalog with a real hidden file.
with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp) / "catalog"
    (base / "parks" / ".portolan").mkdir(parents=True)
    (base / "parks" / ".portolan" / "state.json").write_text("{}")
    (base / "parks" / "README.md").write_text("x")
    (base / "parks" / "collection.json").write_text("{}")
    (base / "catalog.json").write_text("{}")
    coll = base / "parks" / "collection.json"
    for bad in ("../scratch/overview.pmtiles", "./.portolan/state.json", "../../README.md",
                "../../catalog/parks/overview.pmtiles", "./parks.parquet", "./README.md/", "./.", "//", "//?v=1",
                "./x//../README.md"):
        if destination(coll, bad, base)[1]:
            errors.append(f"self-check: {bad} from parks/collection.json counts as published")
    for good, how in (("./README.md", "catalog"), ("../catalog.json", "catalog"), ("./overview.pmtiles", "data"),
                      ("./README.md?v=1", "catalog"), ("./README.md#schema", "catalog"),
                      ("?v=1", "catalog"),
                      ("./items.parquet?next=/../README.md", "data")):
        if destination(coll, good, base)[1] != how:
            errors.append(f"self-check: {good} is not admitted as {how}")
    counts = (checked, skipped, len(errors))
    check_href(BASE / "catalog.json", "./parks/items.parquet", "rel:child", data_ok=False)
    if len(errors) == counts[2]:
        errors.append("self-check: a child link to a data file passed")
    else:
        errors.pop()  # the expected rejection
    checked, skipped = counts[0], counts[1]  # the self-check is not a catalog href
    if not is_remote("https://x.org/a") or is_remote("./a.json?u=https://x.org"):
        errors.append("self-check: is_remote misreads a scheme in a query string")

if skipped:
    print(
        f"note   {skipped} data href(s) not checked: CI_LIGHT is set and the "
        "bytes live in\n       object storage, not git. Run without CI_LIGHT "
        "locally to check them."
    )

if errors:
    print("\n".join(f"error  {e}" for e in errors))
    raise SystemExit(1)

print(f"OK: {checked} relative href(s) across {len(documents)} object(s)")
