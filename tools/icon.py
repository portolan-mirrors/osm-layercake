#!/usr/bin/env python3
"""Draw catalog/_assets/icon.png: a three-tier cake of map layers.

An original mark for this catalog, not the OpenStreetMap or OpenStreetMap US
logo. Each tier is striped in the default-style colours of the layers.

    python3 tools/icon.py
"""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "tools" / "layers.json").read_text())["layers"]
colours = [c["palette"] for c in CFG.values()]

S = 512
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle((8, 8, S - 8, S - 8), radius=96, fill="#f4f1ea")
tiers = [(96, 330, 416, 440), (136, 220, 376, 330), (176, 110, 336, 220)]
i = 0
for x0, y0, x1, y1 in tiers:
    h = (y1 - y0) / 3
    for k in range(3):
        d.rectangle((x0, y0 + k * h, x1, y0 + (k + 1) * h - 4), fill=colours[i % len(colours)])
        i += 1
d.rectangle((72, 440, 440, 456), fill="#5a5048")
out = ROOT / "catalog" / "_assets" / "icon.png"
out.parent.mkdir(parents=True, exist_ok=True)
img.save(out, optimize=True)
print(out, out.stat().st_size)
