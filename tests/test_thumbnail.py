#!/usr/bin/env python3
"""Offline tests for tools/render_thumbnail.py: the 3:2 world frame, and that
a thumbnail is replaced only when the blank probe passes."""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import render_thumbnail as rt  # noqa: E402

errors: list[str] = []

w, s, e, n = rt.frame(*rt.WORLD)
ratio = (rt.mx(e) - rt.mx(w)) / (rt.my(n) - rt.my(s))
if abs(ratio - 1.5) > 0.01:
    errors.append(f"world frame is {ratio:.3f}:1 in Web Mercator, want 1.5")
if w < -180 - 1e-9 or e > 180 + 1e-9:
    errors.append(f"world frame leaves the world: {w} {e}")

OLD = b"old thumbnail"
with tempfile.TemporaryDirectory() as tmp:
    cat, data = Path(tmp) / "catalog", Path(tmp) / "data"
    (cat / "x" / "styles").mkdir(parents=True)
    (data / "x").mkdir(parents=True)
    (cat / "x" / "styles" / "density.json").write_text(json.dumps(
        {"version": 8, "sources": {}, "layers": [{"id": "c", "type": "fill", "source": "overview"}]}))
    (cat / "x" / "collection.json").write_text(json.dumps({"assets": {"style-density": {
        "href": "./styles/density.json", "roles": ["style", "default"]}}}))
    header = bytearray(127)
    header[:7] = b"PMTiles"
    (data / "x" / "overview.pmtiles").write_bytes(bytes(header))
    rt.CAT = cat
    thumb = cat / "x" / "thumbnail.png"

    def run(probe: bytes, blank: bytes) -> bool:
        thumb.write_bytes(OLD)

        def clip(port, style, bbox, size):
            if size != 256:
                return b"full render"
            has_data = any(layer.get("source") == "data" for layer in style["layers"])
            return probe if has_data else blank
        rt.clip = clip
        return rt.render("x", data, 0, 1024)

    if run(b"same", b"same") or thumb.read_bytes() != OLD:
        errors.append("a probe identical to the blank render replaced the thumbnail")
    if run(b"x" * 110, b"y" * 100) or thumb.read_bytes() != OLD:
        errors.append("a probe under 15% larger than blank replaced the thumbnail")
    if not run(b"x" * 200, b"y" * 100) or thumb.read_bytes() != b"full render":
        errors.append("a passing probe did not replace the thumbnail with the full render")

for e_ in errors:
    print(f"error  {e_}")
if errors:
    sys.exit(1)
print("OK: thumbnail frame is 3:2 and the blank probe guards replacement")
