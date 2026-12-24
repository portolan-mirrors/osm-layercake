#!/usr/bin/env python3
"""Every style asset is a legend that the overview tiles can fill.

- Each collection has exactly one default style, and the default differs in
  colour from its siblings' defaults.
- A `match` on `top` lists only values that tools/overview.py can write: the
  layer's configured classes plus `other`, and each of them holds features in
  the measured class totals (tools/stats/<layer>.json).
- A `step` has strictly increasing breaks.
- Every style reads the collection's overview.pmtiles, layer `overview`.

Run: python3 tests/test_styles.py
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CAT = ROOT / "catalog"
CFG = json.loads((ROOT / "tools" / "layers.json").read_text())["layers"]

errors: list[str] = []
defaults: dict[str, str] = {}
for layer, cfg in CFG.items():
    coll = json.loads((CAT / layer / "collection.json").read_text())
    stats = json.loads((ROOT / "tools" / "stats" / f"{layer}.json").read_text())
    totals = stats["overview"]["class_totals"]
    styles = {k: a for k, a in coll["assets"].items() if "style" in a["roles"]}
    dflt = [k for k, a in styles.items() if "default" in a["roles"]]
    if len(dflt) != 1:
        errors.append(f"{layer}: {len(dflt)} default styles")
    # A layer with a class expression needs a categorical style on `top`.
    if "class" in cfg["overview"]:
        cats = [json.loads((CAT / layer / a["href"]).read_text()) for a in styles.values()]
        if not any(lyr["paint"]["fill-color"][:2] == ["match", ["get", "top"]]
                   for doc in cats for lyr in doc["layers"]):
            errors.append(f"{layer}: no categorical style matches on top")
    for key, asset in styles.items():
        doc = json.loads((CAT / layer / asset["href"]).read_text())
        src = doc["sources"]["overview"]
        if src["url"] != "pmtiles://../overview.pmtiles":
            errors.append(f"{layer}/{key}: source is {src['url']}")
        for lyr in doc["layers"]:
            if lyr.get("source-layer") != "overview":
                errors.append(f"{layer}/{key}: layer {lyr['id']} reads {lyr.get('source-layer')}")
            fill = lyr["paint"]["fill-color"]
            if key in dflt:
                # The colours alone: two styles with the same ramp and
                # different breaks or labels look the same on a map.
                colours = fill[2::2] if fill[0] == "step" else fill[3:-1:2] + [fill[-1]]
                defaults[layer] = json.dumps(colours)
            if fill[0] == "match" and fill[1] != ["get", "top"]:
                errors.append(f"{layer}/{key}: match reads {fill[1]}, the overview's class is `top`")
            elif fill[0] == "match":
                values = fill[2:-1:2]
                allowed = set(cfg["overview"].get("classes", [])) | {"other"}
                for v in values:
                    if v not in allowed:
                        errors.append(f"{layer}/{key}: legend value {v!r} is not a class the overview writes")
                    elif not totals.get(v):
                        errors.append(f"{layer}/{key}: legend value {v!r} holds no features")
                if missing := {k for k, n in totals.items() if n} - set(values):
                    errors.append(f"{layer}/{key}: populated classes missing from the legend: {sorted(missing)}")
            elif fill[0] == "step":
                breaks = fill[3::2]
                if any(b >= c for b, c in zip(breaks, breaks[1:])):
                    errors.append(f"{layer}/{key}: step breaks not increasing: {breaks}")
            else:
                errors.append(f"{layer}/{key}: fill-color is {fill[0]}, which gives no legend")
if len(set(defaults.values())) != len(defaults):
    errors.append("two collections share a default style palette")

if errors:
    print("\n".join(f"error  {e}" for e in errors))
    raise SystemExit(1)
print(f"OK: styles of {len(CFG)} collections checked")
