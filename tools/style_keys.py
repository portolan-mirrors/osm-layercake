"""The style files a layer has, by name. Shared by tools/make_catalog.py,
which writes them, and tools/sync.py, which restores exactly those on a failed
run. Dependency-free, so the sync probe can import it."""
from __future__ import annotations

KIND_LAYERS = ("boundaries", "parks", "pois")


def style_keys(layer: str, overview: dict) -> list[str]:
    """density and edit-recency for every layer, then the categorical style on
    the class expression, or the share style for a layer with a share."""
    if "class" in overview:
        third = "dominant-" + ("kind" if layer in KIND_LAYERS else "type")
    else:
        third = "share"
    return ["density", "edit-recency", third]
