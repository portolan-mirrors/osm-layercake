#!/usr/bin/env python3
"""Generate the catalog from tools/layers.json and tools/stats/<layer>.json.

Writes, for each layer:

    catalog/<layer>/collection.json
    catalog/<layer>/README.md
    catalog/<layer>/styles/*.json
    catalog/<layer>/<layer>-current/<layer>-current.json   (the one item)
    <data_dir>/<layer>/items.parquet                       (stac-geoparquet of that item)

and the root catalog/catalog.json and catalog/README.md. The AGENTS.md files
are written by hand and only linked from here.

Every number in the generated JSON and READMEs comes from tools/stats, which
tools/measure.py regenerates after each upstream rebuild. Nothing here is
typed by hand except the prose templates.

    python3 tools/make_catalog.py [--data-dir DIR]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from columns import describe  # noqa: E402
from style_keys import style_keys  # noqa: E402
from publish import load_config  # noqa: E402

CFG = json.loads((ROOT / "tools" / "layers.json").read_text())["layers"]
CAT = ROOT / "catalog"
STATS = ROOT / "tools" / "stats"
SQL = ROOT / "tools" / "upstream-sql"
QUICK = ROOT / "tools" / "quickstart"
config = load_config()
PUBLIC = config["public_base"].rstrip("/")
SLUG = "osm-layercake"
REPO = f"https://github.com/portolan-mirrors/{SLUG}"
ABOUT = f"https://source.coop/portolan-mirrors/{SLUG}"
BROWSER = "https://browser.portolan-sdi.org/#/external/"
CONTACT = "nissim@radiant.earth"
LAYERCAKE = "https://layercake.openstreetmap.us/"
LAYERCAKE_REPO = "https://github.com/osmus/layercake"
ODBL = "https://opendatacommons.org/licenses/odbl/1-0/"
COPYRIGHT = "https://www.openstreetmap.org/copyright"
ATTRIBUTION = "© OpenStreetMap contributors, ODbL 1.0. Layercake by OpenStreetMap US."
NA_OSM = "https://parquetry.geomermaids.com/osm/catalog/catalog.json"
SQL_COMMIT = (SQL / "COMMIT").read_text().strip()

EXT = [
    "https://schemas.portolan-sdi.org/portolan/v0.3.0/schema.json",
    "https://stac-extensions.github.io/file/v2.1.0/schema.json",
    "https://stac-extensions.github.io/table/v1.2.0/schema.json",
    "https://stac-extensions.github.io/web-map-links/v1.3.0/schema.json",
    "https://stac-extensions.github.io/contacts/v1.0.0/schema.json",
]

CONTACTS = [{
    "name": "Portolan Mirrors",
    "organization": "Portolan Mirrors",
    "emails": [{"value": CONTACT}],
    "links": [{"rel": "about", "href": ABOUT, "type": "text/html"}],
    "roles": ["host", "maintainer"],
}]

PROVIDERS = [
    {"name": "OpenStreetMap contributors", "roles": ["producer", "licensor"],
     "url": COPYRIGHT,
     "description": "The volunteers who map OpenStreetMap. The OpenStreetMap Foundation publishes the "
                    "database under the Open Database License 1.0."},
    {"name": "OpenStreetMap US", "roles": ["processor"], "url": LAYERCAKE,
     "description": "Builds Layercake: extracts the thematic layers from the OSM planet file with DuckDB "
                    "and duckdb-osmium, writes them as GeoParquet and serves them at "
                    "data.openstreetmap.us."},
    {"name": "Portolan Mirrors", "roles": ["host"], "url": ABOUT, "email": CONTACT,
     "description": "Maintains this catalog: the STAC metadata, the measured sizes and checksums, the "
                    "density overview tiles and styles, and the documentation. It hosts none of the "
                    "Layercake files."},
]

LICENSE_LINK = {"rel": "license", "href": ODBL, "type": "text/html",
                "title": "Open Data Commons Open Database License (ODbL) 1.0"}

TAB10 = ["#4e79a7", "#f28e2b", "#e15759", "#76b7b2", "#59a14f", "#edc948", "#b07aa1",
         "#ff9da7", "#9c755f", "#bab0ac"]
RECENCY = [(None, "#d73027"), (2012, "#fc8d59"), (2016, "#fee090"), (2019, "#e0f3f8"),
           (2022, "#91bfdb"), (2024, "#4575b4")]


# ---------------------------------------------------------------- helpers

def n(x: int) -> str:
    return f"{x:,}"


def gib(b: int) -> str:
    return f"{b / 2**30:.1f} GiB" if b >= 2**30 else f"{b / 2**20:.0f} MiB"


def day(ts: str) -> str:
    return ts[:10]


def browser(path: str) -> str:
    return BROWSER + f"{PUBLIC}/{path}".removeprefix("https://")


def nav_links(path: str, title: str) -> list[dict]:
    return [
        {"rel": "alternate", "href": browser(path), "type": "text/html",
         "title": f"{title} in the Portolan data browser"},
        {"rel": "vcs", "href": REPO, "type": "text/html", "title": "Source repository"},
        {"rel": "issues", "href": f"{REPO}/issues", "type": "text/html", "title": "Issue tracker"},
        {"rel": "about", "href": ABOUT, "type": "text/html", "title": "Hosting page on Source Cooperative"},
    ]


def nav_line(path: str) -> str:
    return (f"[Open in data browser]({browser(path)}) · [Source repository]({REPO}) · "
            f"[Report a problem]({REPO}/issues) · [Hosting page]({ABOUT})")


def file_info(path: Path) -> dict:
    data = path.read_bytes()
    return {"file:size": len(data), "file:checksum": "1220" + hashlib.sha256(data).hexdigest()}


def write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def bbox_polygon(b: list[float]) -> dict:
    x0, y0, x1, y1 = b
    return {"type": "Polygon", "coordinates": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]]}


def mix(hex_a: str, hex_b: str, t: float) -> str:
    a = [int(hex_a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(hex_b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


# Where the lightest class starts between near-white and the base colour. At
# 0 the sparsest cells were near-white, which vanished on the light grey
# basemap and left most of the world's mapped cells unseen.
RAMP_FLOOR = 0.3


def ramp(base: str, k: int = 6) -> list[str]:
    """k colours from a pale tint of base to a darker shade of it."""
    dark = mix(base, "#000000", 0.35)
    out = []
    for i in range(k):
        t = i / (k - 1)
        out.append(mix("#f4f1ea", base, RAMP_FLOOR + (1 - RAMP_FLOOR) * t / 0.8) if t <= 0.8
                   else mix(base, dark, (t - 0.8) / 0.2))
    return out


def nice(x: float) -> float:
    """Round a break to two significant figures."""
    return float(f"{x:.2g}")


def stats(layer: str) -> dict:
    return json.loads((STATS / f"{layer}.json").read_text())


def geometry_types(s: dict) -> list[str]:
    return s["geo"]["columns"]["geometry"].get("geometry_types", [])


# ---------------------------------------------------------------- styles

def style_doc(name: str, layer: str, fill: list, legend_note: str) -> dict:
    return {
        "version": 8,
        "name": name,
        "metadata": {"portolan:note": legend_note},
        "sources": {"overview": {"type": "vector", "url": "pmtiles://../overview.pmtiles",
                                 "attribution": ATTRIBUTION}},
        "layers": [{
            "id": f"{layer}-cells", "type": "fill", "source": "overview", "source-layer": "overview",
            "paint": {"fill-color": fill, "fill-opacity": 0.82, "fill-outline-color": "rgba(0,0,0,0.08)"},
        }],
    }


def density_breaks(s: dict) -> list[float]:
    # The coarsest band is the first view and the thumbnail, so the classes are cut on it. Finer
    # bands hold denser cells and read darker as you zoom in.
    q = s["overview"]["bands"][0]["density_quantiles"]
    out: list[float] = []
    for p in ("0.2", "0.4", "0.6", "0.8", "0.95"):
        b = nice(q[p])
        if not out or b > out[-1]:
            out.append(b)
    return out


def default_title(styles: dict[str, dict]) -> str:
    return next(st["title"] for st in styles.values() if st["default"]).lower()


def make_styles(layer: str, s: dict) -> dict[str, dict]:
    c = CFG[layer]
    ov = c["overview"]
    styles: dict[str, dict] = {}
    breaks = density_breaks(s)
    cols = ramp(c["palette"], len(breaks) + 1)
    step = ["step", ["get", "d"], cols[0]]
    for b, col in zip(breaks, cols[1:]):
        step += [b, col]
    styles["density"] = {
        "doc": style_doc(f"{c['title']} per km²", layer, step,
                         "Breaks at the 20/40/60/80/95th percentiles of the 2° grid's density."),
        "title": f"{c['title']} per square kilometre",
        "description": (f"Features per km² in each grid cell, in {len(breaks) + 1} classes cut "
                        "near the 20th, 40th, 60th, 80th and 95th percentiles of the coarsest (2°) grid, so "
                        "cells read darker as you zoom in to the finer grids. A "
                        "feature counts in the cell that holds the centre of its bounding box. Density "
                        "reflects mapping effort as much as the world: see the known limitations."),
        "default": c.get("default_style", "density") == "density",
    }
    rec = ["step", ["get", "yr"], RECENCY[0][1]]
    for year, col in RECENCY[1:]:
        rec += [year, col]
    styles["edit-recency"] = {
        "doc": style_doc("Mean year of last edit", layer, rec,
                         "Breaks at 2012, 2016, 2019, 2022 and 2024."),
        "title": "Mean year of last edit",
        "description": ("The mean `timestamp` of the cell's features, as a year: red where the features were "
                        "last touched before 2012, blue where they were edited since 2024. Old does not mean "
                        "wrong, but it marks where nobody has checked the map in a long time."),
        "default": False,
    }
    if "class" in ov:
        # `other` only when some feature fell outside the configured classes.
        values = ov["classes"] + (["other"] if s["overview"]["class_totals"].get("other") else [])
        m = ["match", ["get", "top"]]
        for v, col in zip(values, TAB10):
            m += [v, col]
        m.append("#cccccc")
        key = style_keys(layer, ov)[2]
        styles[key] = {
            "doc": style_doc(ov["class_title"], layer, m, "One colour per value of `top`."),
            "title": ov["class_title"],
            "description": ov["class_description"] + (
                " Values outside the legend are pooled as `other` before the most common is chosen."
                if "other" in values else ""),
            "default": c.get("default_style") == "class",
            "values": values,
        }
    else:
        sh = ["step", ["get", "share"], "#f1eef6"]
        for b, col in zip((0.2, 0.4, 0.6, 0.8), ("#bdc9e1", "#74a9cf", "#2b8cbe", "#045a8d")):
            sh += [b, col]
        styles[style_keys(layer, ov)[2]] = {
            "doc": style_doc(ov["share_title"], layer, sh, "Breaks at 20, 40, 60 and 80 percent."),
            "title": ov["share_title"],
            "description": ov["share_description"],
            "default": False,
        }
    assert list(styles) == style_keys(layer, ov), (layer, list(styles))
    return styles


# ---------------------------------------------------------------- collections

def collection_description(layer: str, s: dict) -> str:
    c = CFG[layer]
    return (
        f"{c['summary'].rstrip('.')}, from [OpenStreetMap]({COPYRIGHT}): {n(s['row_count'])} features in one "
        f"planet-wide GeoParquet file from [Layercake]({LAYERCAKE}), the thematic extracts that "
        f"[OpenStreetMap US](https://openstreetmap.us/) builds from the OSM planet file. The file stays at "
        f"data.openstreetmap.us and is replaced in place when Layercake rebuilds; this collection links it, "
        f"re-measures its size, checksum, row count and schema after each rebuild, and adds a "
        f"feature-density overview map. The columns expose OSM tags alongside element metadata, geometry and a few derived fields; the schema says which is which. The current file holds edits up to "
        f"{day(s['edited_max'])}. Licensed under the [ODbL 1.0]({ODBL}): credit \"© OpenStreetMap "
        f"contributors\" and share adapted databases alike. Read [AGENTS.md](AGENTS.md) before you query."
    )


def make_item(layer: str, s: dict) -> dict:
    iid = f"{layer}-current"
    bbox = s["geo"]["columns"]["geometry"]["bbox"]
    return {
        "type": "Feature",
        "stac_version": "1.1.0",
        "stac_extensions": EXT[1:3],
        "id": iid,
        "collection": layer,
        "bbox": bbox,
        "geometry": bbox_polygon(bbox),
        "properties": {
            "title": f"{CFG[layer]['title']}: the current Layercake file",
            "description": ("The file at its fixed URL as measured on the date in `updated`. Layercake "
                            "overwrites it in place, so this item describes a moving snapshot."),
            "datetime": None,
            "start_datetime": s["edited_min"],
            "end_datetime": s["edited_max"],
            "created": s["last_modified"],
            "updated": s["measured"],
            "layercake:source_updated": s["last_modified"],
            "layercake:etag": s["etag"],
            "table:row_count": s["row_count"],
        },
        "assets": {
            "data": {
                "href": s["url"], "type": "application/vnd.apache.parquet", "roles": ["data"],
                "title": f"Layercake {layer}.parquet (GeoParquet, at data.openstreetmap.us)",
                "description": "The current file, linked in place. Its bytes change when Layercake rebuilds.",
                "file:size": s["size"], "file:checksum": s["checksum"],
                "table:row_count": s["row_count"], "table:primary_geometry": "geometry",
            },
            "metadata": {
                "href": s["description_json"]["url"], "type": "application/json", "roles": ["metadata"],
                "title": f"Layercake {layer}.description.json",
                "description": "The Parquet schema, GeoParquet metadata and row count Layercake writes beside the file.",
                "file:size": s["description_json"]["size"], "file:checksum": s["description_json"]["checksum"],
            },
        },
        "links": [
            {"rel": "root", "href": "../../catalog.json", "type": "application/json",
             "title": "OpenStreetMap Layercake"},
            {"rel": "parent", "href": "../collection.json", "type": "application/json",
             "title": f"OpenStreetMap {CFG[layer]['title']}"},
            {"rel": "collection", "href": "../collection.json", "type": "application/json",
             "title": f"OpenStreetMap {CFG[layer]['title']}"},
            {"rel": "self", "href": f"{PUBLIC}/{layer}/{iid}/{iid}.json", "type": "application/geo+json"},
            {"rel": "via", "href": f"{LAYERCAKE}layers/{layer}/", "type": "text/html",
             "title": f"Layercake {layer} layer page"},
            LICENSE_LINK,
        ],
    }


def write_items_parquet(item: dict, out: Path) -> dict:
    import stac_geoparquet.arrow as sga
    import pyarrow as pa

    table = pa.Table.from_batches(sga.parse_stac_items_to_arrow([item]))
    out.parent.mkdir(parents=True, exist_ok=True)
    sga.to_parquet(table, out)
    return file_info(out)


def make_collection(layer: str, s: dict, styles: dict, item: dict, data_dir: Path) -> dict:
    c = CFG[layer]
    title = f"OpenStreetMap {c['title']}"
    cols, unexplained = describe(layer, (SQL / f"{layer}.sql").read_text(), s["schema"])
    if unexplained:
        print(f"warning  {layer}: columns not in the upstream SQL: {unexplained}", file=sys.stderr)
    d = CAT / layer
    assets: dict[str, dict] = {
        "data": {
            "href": s["url"], "type": "application/vnd.apache.parquet", "roles": ["data"],
            "title": f"Layercake {layer}.parquet (GeoParquet 1.0, at data.openstreetmap.us)",
            "description": ("The whole layer, linked in place at OpenStreetMap US. Layercake replaces the "
                            "file when it rebuilds; `file:size` and `file:checksum` are the values measured "
                            "on the date in `updated`."),
            "file:size": s["size"], "file:checksum": s["checksum"],
            "table:row_count": s["row_count"], "table:primary_geometry": "geometry",
        },
    }
    ip = data_dir / layer / "items.parquet"
    assets["items"] = {
        "href": "./items.parquet", "type": "application/vnd.apache.parquet", "roles": ["collection-mirror"],
        "title": "Item mirror (stac-geoparquet)",
        "description": "The collection's one item as stac-geoparquet, regenerated with it on each sync.",
        **write_items_parquet(item, ip),
    }
    pm = data_dir / layer / "overview.pmtiles"
    ov = s["overview"]
    assets["overview"] = {
        "href": "./overview.pmtiles", "type": "application/vnd.pmtiles", "roles": ["visual"],
        "title": "Feature-density overview (PMTiles, derived)",
        "description": (f"Square grid cells with feature counts, built by this catalog from the GeoParquet: "
                        f"{' / '.join(str(b['cell_degrees']) + '°' for b in ov['bands'])} cells for zooms "
                        f"{', '.join(str(b['minzoom']) + '–' + str(b['maxzoom']) for b in ov['bands'])}. "
                        "Layer `overview`, attributes `n`, `d`, `yr` and `top`/`top_share` or `share`. "
                        "Not the features themselves."),
        "pmtiles:layers": ["overview"],
        # From the stats, not the file: a sync rebuilds only the changed layers' tiles, so the
        # others are not on the runner. tools/overview.py hashed each file when it built it.
        "file:size": ov["pmtiles_bytes"], "file:checksum": ov["pmtiles_checksum"],
    }
    if pm.exists() and file_info(pm)["file:checksum"] != ov["pmtiles_checksum"]:
        raise SystemExit(f"{pm} does not match tools/stats/{layer}.json; rerun tools/overview.py and tools/measure.py")
    for key, st in styles.items():
        path = d / "styles" / f"{key}.json"
        write_json(path, st["doc"])
        assets[f"style-{key}"] = {
            "href": f"./styles/{key}.json", "type": "application/vnd.mapbox.style+json",
            "roles": ["style", "default"] if st["default"] else ["style"],
            "title": st["title"], "description": st["description"], **file_info(path),
        }
    thumb = d / "thumbnail.png"
    if thumb.exists():
        assets["thumbnail"] = {
            "href": "./thumbnail.png", "type": "image/png", "roles": ["thumbnail"],
            "title": "Thumbnail of the default style",
            "description": (f"The default style, {default_title(styles)}, rendered over a light "
                            "basemap, framed at 3:2 on the inhabited world."),
            **file_info(thumb),
        }
    assets["metadata"] = {
        "href": s["description_json"]["url"], "type": "application/json", "roles": ["metadata"],
        "title": f"Layercake {layer}.description.json",
        "description": "The Parquet schema, GeoParquet metadata and row count Layercake writes beside the file.",
        "file:size": s["description_json"]["size"], "file:checksum": s["description_json"]["checksum"],
    }
    assets["source-sql"] = {
        "href": f"https://raw.githubusercontent.com/osmus/layercake/{SQL_COMMIT}/sql/{layer}.sql",
        "type": "text/plain", "roles": ["metadata"],
        "title": f"Layercake sql/{layer}.sql at {SQL_COMMIT[:7]}",
        "description": ("The DuckDB query that selects the features and builds each column, at the upstream "
                        "commit this catalog last read. The column descriptions here are read from it."),
        **file_info(SQL / f"{layer}.sql"),
    }
    others = [x for x in CFG if x != layer]
    coll = {
        "type": "Collection",
        "stac_version": "1.1.0",
        "stac_extensions": EXT,
        "id": layer,
        "title": title,
        "description": collection_description(layer, s),
        "license": "ODbL-1.0",
        "keywords": ["OpenStreetMap", "OSM", "Layercake", c["title"].lower(), "GeoParquet", "global",
                     "ODbL", "license:share-alike"],
        "providers": PROVIDERS,
        "contacts": CONTACTS,
        "attribution": ATTRIBUTION,
        "extent": {
            "spatial": {"bbox": [s["geo"]["columns"]["geometry"]["bbox"]]},
            "temporal": {"interval": [[s["edited_min"], s["edited_max"]]]},
        },
        "updated": s["measured"],
        "layercake:source_updated": s["last_modified"],
        "layercake:etag": s["etag"],
        "table:row_count": s["row_count"],
        "table:primary_geometry": "geometry",
        "table:columns": cols,
        "assets": assets,
        "links": [
            {"rel": "root", "href": "../catalog.json", "type": "application/json", "title": "OpenStreetMap Layercake"},
            {"rel": "parent", "href": "../catalog.json", "type": "application/json", "title": "OpenStreetMap Layercake"},
            {"rel": "self", "href": f"{PUBLIC}/{layer}/collection.json", "type": "application/json", "title": title},
            {"rel": "describedby", "href": "./README.md", "type": "text/markdown", "title": "Collection README"},
            {"rel": "agents", "href": "./AGENTS.md", "type": "text/markdown", "title": "Collection agent guide"},
            {"rel": "via", "href": f"{LAYERCAKE}layers/{layer}/", "type": "text/html",
             "title": f"Layercake {c['title']} layer page (original source)"},
            LICENSE_LINK,
            {"rel": "pmtiles", "href": "./overview.pmtiles", "type": "application/vnd.pmtiles",
             "title": "Feature-density overview", "pmtiles:layers": ["overview"]},
            *[{"rel": "related", "href": f"../{o}/collection.json", "type": "application/json",
               "title": f"OpenStreetMap {CFG[o]['title']}"} for o in others],
            *nav_links(f"{layer}/collection.json", title),
            {"rel": "item", "href": f"./{item['id']}/{item['id']}.json", "type": "application/geo+json",
             "title": item["properties"]["title"]},
        ],
    }
    return coll


def schema_table(cols: list[dict]) -> str:
    rows = ["| Column | Type | Meaning |", "|---|---|---|"]
    for col in cols:
        rows.append(f"| `{col['name']}` | `{col['type']}` | {col['description']} |")
    return "\n".join(rows)


def coll_readme(layer: str, s: dict, coll: dict, styles: dict) -> str:
    c = CFG[layer]
    ov = s["overview"]
    gridded = ov["features_gridded"]
    nogeom = s["row_count"] - gridded
    quick = (QUICK / f"{layer}.sql").read_text().strip()
    gtypes = ", ".join(geometry_types(s)) or "not declared"
    style_rows = "\n".join(f"| `styles/{k}.json` | {st['title']}{' (default)' if st['default'] else ''} | {st['description']} |"
                           for k, st in styles.items())
    return f"""# {coll['title']}

{nav_line(f'{layer}/collection.json')}

{coll['description'].split(' Read [AGENTS.md]')[0]}

Agents and anyone writing queries: read [AGENTS.md](AGENTS.md) first.

## What a row is

One row is one OpenStreetMap element. {c['selection']} The rule is the `WHERE` clause of
[`sql/{layer}.sql`]({LAYERCAKE_REPO}/blob/{SQL_COMMIT}/sql/{layer}.sql) in the Layercake repository.
Geometry types in the file: {gtypes}.

## This snapshot

| | |
|---|---|
| Rows | {n(s['row_count'])} |
| File size | {n(s['size'])} bytes ({gib(s['size'])}) |
| Row groups | {n(s['row_groups'])} |
| Newest edit in the file | {s['edited_max']} |
| Oldest last-edit in the file | {s['edited_min']} |
| File written by Layercake (Last-Modified) | {s['last_modified']} |
| Measured by this catalog | {s['measured']} |
| sha256 multihash | `{s['checksum']}` |

The file is a **moving snapshot**: Layercake overwrites `{layer}.parquet` at the same URL when it rebuilds,
and this table is re-measured by the next successful daily sync. To pin a result, download the file and record its checksum. The
[catalog README](../README.md#how-this-catalog-stays-current) explains the cycle.

## Quick start

DuckDB 2.0 or newer reads the file straight from its URL with HTTP range requests. A filter on the `bbox`
struct column lets DuckDB skip row groups, so a city-sized query reads megabytes, not the whole file.

```sql
{quick}
```

The [agent guide](AGENTS.md) has more recipes, including joins with the other layers.

## Schema

Each column is described from the expression in the upstream SQL that builds it. A column that holds
one tag keeps its values as mappers entered them, with no cleaning; list columns split a tag on `;`, map
columns gather every tag with one prefix, and a few columns are cast or derived, as their descriptions
say. Follow the wiki link for what a tag's values mean.

{schema_table(coll['table:columns'])}

## Overview map and styles

Layercake publishes no tiles, and planet-scale tiles of the full features are out of scope here. The
collection's `overview.pmtiles` is a derived density grid instead: {n(gridded)} features counted into square
cells, {' / '.join(str(b['cell_degrees']) + '°' for b in ov['bands'])} for zoom bands
{', '.join(str(b['minzoom']) + '–' + str(b['maxzoom']) for b in ov['bands'])}
({', '.join(n(b['cells']) for b in ov['bands'])} cells). It is rebuilt with each upstream rebuild by
`tools/overview.py`. Above zoom 8 the browser overzooms the finest cells; to see features, query the
GeoParquet.

| Style | Shows | How to read it |
|---|---|---|
{style_rows}

## Known limitations

- OpenStreetMap is mapped by volunteers. Coverage and detail vary by place and by mapper, and Layercake
  applies no quality checks; the density map shows mapping effort as much as what is on the ground.
- Tag values are free text. Expect synonyms, typos and [skunked tags](https://wiki.openstreetmap.org/wiki/Skunked_tag).
- {n(nogeom)} rows have no geometry (Layercake v0.4.0 keeps an element whose geometry failed to build) and are
  absent from the overview grid.
- Layercake is marked experimental upstream, and its schema has changed between releases
  ([changelog]({LAYERCAKE_REPO}/blob/main/CHANGELOG.md)). The column list on this page is re-read from the
  file after every rebuild.
{c.get('limitations_md', '')}
## License and attribution

© OpenStreetMap contributors, [ODbL 1.0]({ODBL}) ([OSM copyright page]({COPYRIGHT})). Credit
"© OpenStreetMap contributors" wherever you use this layer or show a map made from it, and if you publicly
use an adapted database made from it (a filtered or joined copy, for example), offer that database under the
ODbL. The overview tiles are
a derived database under the same licence. The [catalog README](../README.md#license) covers the remaining
terms.

## Provenance

- Source: [Layercake {c['title']} page]({LAYERCAKE}layers/{layer}/), file
  `{s['url']}`, built by [osmus/layercake]({LAYERCAKE_REPO}) from the OSM planet file.
- This catalog reads the file in place. `tools/measure.py` computes the sha256 from the full bytes and reads
  the row count, schema, bounding box and the `timestamp` range from the Parquet footer and row-group
  statistics. `tools/overview.py` builds the density grid. Nothing in the file is changed or copied.
- Maintainer: Portolan Mirrors, {CONTACT}. Issues: [{REPO}/issues]({REPO}/issues).
"""


# ---------------------------------------------------------------- root

def make_root(colls: dict[str, dict], all_stats: dict[str, dict]) -> dict:
    updated = max(c["updated"] for c in colls.values())
    return {
        "type": "Catalog",
        "stac_version": "1.1.0",
        "stac_extensions": [EXT[0], EXT[4]],
        "id": SLUG,
        "title": "OpenStreetMap Layercake",
        "description": (
            f"[OpenStreetMap]({COPYRIGHT}) as nine planet-wide thematic GeoParquet layers: addresses, "
            "boundaries, buildings, highways, parks, points of interest, settlements, waterways and wetlands. "
            f"[Layercake]({LAYERCAKE}) is built by [OpenStreetMap US](https://openstreetmap.us/), which hosts "
            "the files and overwrites them when it rebuilds from a newer planet file. This catalog links each "
            "file in place, re-measures its size, checksum and schema after every rebuild, and adds a "
            f"density overview map per layer. ODbL 1.0, © OpenStreetMap contributors. Read "
            "[AGENTS.md](AGENTS.md) before you query."),
        "keywords": ["OpenStreetMap", "OSM", "Layercake", "GeoParquet", "global", "buildings", "roads",
                     "points of interest", "addresses", "boundaries", "ODbL"],
        "contacts": CONTACTS,
        "updated": updated,
        "links": [
            {"rel": "root", "href": "./catalog.json", "type": "application/json", "title": "OpenStreetMap Layercake"},
            {"rel": "self", "href": f"{PUBLIC}/catalog.json", "type": "application/json",
             "title": "OpenStreetMap Layercake"},
            {"rel": "describedby", "href": "./README.md", "type": "text/markdown", "title": "Catalog README"},
            {"rel": "agents", "href": "./AGENTS.md", "type": "text/markdown", "title": "Catalog agent guide"},
            {"rel": "icon", "href": "./_assets/icon.png", "type": "image/png",
             "title": "OpenStreetMap Layercake catalog icon (tools/icon.py)"},
            {"rel": "via", "href": LAYERCAKE, "type": "text/html", "title": "Layercake, by OpenStreetMap US"},
            LICENSE_LINK,
            {"rel": "related", "href": NA_OSM, "type": "application/json",
             "title": "OpenStreetMap for North America (Portolan catalog by Geomermaids)"},
            *nav_links("catalog.json", "OpenStreetMap Layercake"),
            *[{"rel": "child", "href": f"./{k}/collection.json", "type": "application/json",
               "title": v["title"]} for k, v in colls.items()],
        ],
    }


def root_readme(colls: dict[str, dict], all_stats: dict[str, dict]) -> str:
    rows = "\n".join(
        f"| [{v['title']}]({k}/README.md) | {CFG[k]['summary'].rstrip('.')} | {n(all_stats[k]['row_count'])} | "
        f"{gib(all_stats[k]['size'])} | {day(all_stats[k]['edited_max'])} |"
        for k, v in colls.items())
    total = sum(s["size"] for s in all_stats.values())
    return f"""# OpenStreetMap Layercake

{nav_line('catalog.json')}

[OpenStreetMap]({COPYRIGHT}) is a map of the world made by volunteers: roads and paths, buildings, shops
and hospitals, rivers, parks, administrative boundaries, place names and street addresses. Its native
format, the 80 GB planet PBF file, needs specialist tools. [Layercake]({LAYERCAKE}), a project of
[OpenStreetMap US](https://openstreetmap.us/), cuts it into thematic layers and writes each as one
GeoParquet file of OSM tags alongside element metadata, geometry and a few derived fields, so DuckDB, GeoPandas or QGIS can read it from a URL.

This catalog describes those files where OpenStreetMap US hosts them. It copies no data. It adds STAC
metadata with the measured size, checksum, row count and column meanings of each file, a stac-geoparquet item
mirror, a density overview map with three styles per layer, and these guides. Agents: read
[AGENTS.md](AGENTS.md) first.

## Layers

| Layer | What it holds | Rows | File | Edits up to |
|---|---|---|---|---|
{rows}

{len(colls)} files, {gib(total)} in all at data.openstreetmap.us. The numbers are re-measured after every
upstream rebuild.

## How this catalog stays current

Layercake overwrites each file in place when it rebuilds; it keeps no archive and states no schedule. A
GitHub Actions workflow in the [source repository]({REPO}) sends a HEAD request for each file every day, and
reads the newest commit on the main branch of osmus/layercake. When an ETag changes, it re-measures that layer (sha256 of the
full file, footer, schema, extents), rebuilds its overview tiles, regenerates its STAC and README, publishes
them here and commits them to git. A new upstream commit refreshes the vendored SQL and regenerates and
republishes the catalog, even when no SQL file changed. A scheduled run with neither change publishes
nothing. So the metadata lags a rebuild until the next successful sync:
usually under a day, longer if the file is replaced again mid-measurement (that layer waits for the next run)
or a run fails (which opens, or comments on, one `sync-failure` issue in the repository). A query against the URL always reads
the newest file: between a rebuild and the next sync, a collection's size and checksum describe the previous
file. A query run today and the same query next month can return different rows. To pin a result, download
the file and record its checksum.

## License

The data is © OpenStreetMap contributors and available under the
[Open Database License 1.0]({ODBL}) ([OSM copyright page]({COPYRIGHT})). Layercake's README says its extracts
are subject to the same license. In short:

- **Attribute.** Credit "© OpenStreetMap contributors" wherever you use the data or show a map made from it.
- **Share alike.** If you publicly use an adapted database (for example a filtered or joined copy of a
  layer), you must offer that database under the ODbL.
- **Keep open.** If you distribute the database with technical restrictions, also offer a copy without them.
- A *produced work* such as a map image or a chart may be under any licence, but it must still carry the
  attribution and say that it was made from an ODbL database; see the OSM Foundation's
  [produced work guideline](https://osmfoundation.org/wiki/Licence/Community_Guidelines/Produced_Work_-_Guideline).

The STAC metadata and the overview tiles of this catalog are published under the same licence.

## Related

- [OpenStreetMap for North America]({NA_OSM}), a Portolan catalog of OSM extracts for one continent.
- The [Layercake data browser]({LAYERCAKE}explore/) from OpenStreetMap US.

Maintained by Portolan Mirrors ({CONTACT}). Report problems in the [issue tracker]({REPO}/issues).
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", type=Path, default=(ROOT / config["data_dir"]).resolve())
    a = ap.parse_args()
    colls: dict[str, dict] = {}
    all_stats: dict[str, dict] = {}
    for layer in CFG:
        s = stats(layer)
        all_stats[layer] = s
        styles = make_styles(layer, s)
        item = make_item(layer, s)
        write_json(CAT / layer / item["id"] / f"{item['id']}.json", item)
        coll = make_collection(layer, s, styles, item, a.data_dir)
        write_json(CAT / layer / "collection.json", coll)
        (CAT / layer / "README.md").write_text(coll_readme(layer, s, coll, styles))
        colls[layer] = coll
    write_json(CAT / "catalog.json", make_root(colls, all_stats))
    (CAT / "README.md").write_text(root_readme(colls, all_stats))
    print(f"wrote {len(colls)} collections, updated {max(c['updated'] for c in colls.values())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
