# OpenStreetMap Buildings

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/osm-layercake/buildings/collection.json) · [Source repository](https://github.com/portolan-mirrors/osm-layercake) · [Report a problem](https://github.com/portolan-mirrors/osm-layercake/issues) · [Hosting page](https://source.coop/portolan-mirrors/osm-layercake)

Permanent, human-made structures with a roof, from [OpenStreetMap](https://www.openstreetmap.org/copyright): 714,900,622 features in one planet-wide GeoParquet file from [Layercake](https://layercake.openstreetmap.us/), the thematic extracts that [OpenStreetMap US](https://openstreetmap.us/) builds from the OSM planet file. The file stays at data.openstreetmap.us and is replaced in place when Layercake rebuilds; this collection links it, re-measures its size, checksum, row count and schema after each rebuild, and adds a feature-density overview map. The columns expose OSM tags alongside element metadata, geometry and a few derived fields; the schema says which is which. The current file holds edits up to 2026-12-03. Licensed under the [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/): credit "© OpenStreetMap contributors" and share adapted databases alike.

Agents and anyone writing queries: read [AGENTS.md](AGENTS.md) first.

## What a row is

One row is one OpenStreetMap element. Every OSM area whose `building` tag is set to any value. `building:part` areas without `building` are not included. The rule is the `WHERE` clause of
[`sql/buildings.sql`](https://github.com/osmus/layercake/blob/613790e2de2cfd071511cd91655f5b103681c9a6/sql/buildings.sql) in the Layercake repository.
Geometry types in the file: Polygon, MultiPolygon.

## This snapshot

| | |
|---|---|
| Rows | 714,900,622 |
| File size | 46,411,220,380 bytes (43.2 GiB) |
| Row groups | 5,818 |
| Newest edit in the file | 2026-12-03T12:59:17Z |
| Oldest last-edit in the file | 2006-12-15T21:59:13Z |
| File written by Layercake (Last-Modified) | 2026-12-13T15:45:20Z |
| Measured by this catalog | 2026-12-24T22:53:38Z |
| sha256 multihash | `122036c9c927b1f6f02304fe1cc5ca9d3dabc6a3deda602fc6c48d54d6e4dc86b454` |

The file is a **moving snapshot**. OpenStreetMap US rebuilds Layercake from a newer planet file and
overwrites `buildings.parquet` at the same URL, with no archive of earlier builds. A query run today and the
same query next month can return different rows. This catalog's sync checks the file's ETag every day and,
after a rebuild, re-measures everything in the table above and rewrites this page; between a rebuild and the
next sync the size and checksum here describe the previous file. To pin a result, download the file and
record its checksum. The publisher states no rebuild schedule.

## Quick start

DuckDB 2.0 or newer reads the file straight from its URL with HTTP range requests. A filter on the `bbox`
struct column lets DuckDB skip row groups, so a city-sized query reads megabytes, not the whole file.

```sql
-- Building types in central Nairobi
SELECT building, count(*) AS buildings
FROM read_parquet('https://data.openstreetmap.us/layercake/buildings.parquet')
WHERE bbox.xmin BETWEEN 36.80 AND 36.84 AND bbox.ymin BETWEEN -1.30 AND -1.27
GROUP BY 1 ORDER BY 2 DESC LIMIT 5;
```

The [agent guide](AGENTS.md) has more recipes, including joins with the other layers.

## Schema

Each column is described from the expression in the upstream SQL that builds it. A column that holds
one tag keeps its values as mappers entered them, with no cleaning; list columns split a tag on `;`, map
columns gather every tag with one prefix, and a few columns are cast or derived, as their descriptions
say. Follow the wiki link for what a tag's values mean.

| Column | Type | Meaning |
|---|---|---|
| `type` | `VARCHAR` | OSM element type the feature was built from: `node`, `way` or `relation`. |
| `id` | `BIGINT` | OSM element id. Unique only together with `type`: way 5 and node 5 are different elements. The element is at `https://www.openstreetmap.org/<type>/<id>`. |
| `building` | `VARCHAR` | Value of the OSM tag [`building`](https://wiki.openstreetmap.org/wiki/Key:building), copied verbatim. |
| `building:levels` | `VARCHAR` | Value of the OSM tag [`building:levels`](https://wiki.openstreetmap.org/wiki/Key:building:levels), copied verbatim. |
| `building:flats` | `VARCHAR` | Value of the OSM tag [`building:flats`](https://wiki.openstreetmap.org/wiki/Key:building:flats), copied verbatim. |
| `building:material` | `VARCHAR` | Value of the OSM tag [`building:material`](https://wiki.openstreetmap.org/wiki/Key:building:material), copied verbatim. |
| `building:colour` | `VARCHAR` | Value of the OSM tag [`building:colour`](https://wiki.openstreetmap.org/wiki/Key:building:colour), copied verbatim. |
| `building:part` | `VARCHAR` | Value of the OSM tag [`building:part`](https://wiki.openstreetmap.org/wiki/Key:building:part), copied verbatim. |
| `building:use` | `VARCHAR` | Value of the OSM tag [`building:use`](https://wiki.openstreetmap.org/wiki/Key:building:use), copied verbatim. |
| `name` | `VARCHAR` | Value of the OSM tag [`name`](https://wiki.openstreetmap.org/wiki/Key:name), copied verbatim. |
| `website` | `VARCHAR` | Value of the OSM tag [`website`](https://wiki.openstreetmap.org/wiki/Key:website), copied verbatim. |
| `wikipedia` | `VARCHAR` | Value of the OSM tag [`wikipedia`](https://wiki.openstreetmap.org/wiki/Key:wikipedia), copied verbatim. |
| `wikidata` | `VARCHAR` | Value of the OSM tag [`wikidata`](https://wiki.openstreetmap.org/wiki/Key:wikidata), copied verbatim. |
| `height` | `VARCHAR` | Value of the OSM tag [`height`](https://wiki.openstreetmap.org/wiki/Key:height), copied verbatim. |
| `roof:shape` | `VARCHAR` | Value of the OSM tag [`roof:shape`](https://wiki.openstreetmap.org/wiki/Key:roof:shape), copied verbatim. |
| `roof:levels` | `VARCHAR` | Value of the OSM tag [`roof:levels`](https://wiki.openstreetmap.org/wiki/Key:roof:levels), copied verbatim. |
| `roof:colour` | `VARCHAR` | Value of the OSM tag [`roof:colour`](https://wiki.openstreetmap.org/wiki/Key:roof:colour), copied verbatim. |
| `roof:material` | `VARCHAR` | Value of the OSM tag [`roof:material`](https://wiki.openstreetmap.org/wiki/Key:roof:material), copied verbatim. |
| `roof:orientation` | `VARCHAR` | Value of the OSM tag [`roof:orientation`](https://wiki.openstreetmap.org/wiki/Key:roof:orientation), copied verbatim. |
| `roof:height` | `VARCHAR` | Value of the OSM tag [`roof:height`](https://wiki.openstreetmap.org/wiki/Key:roof:height), copied verbatim. |
| `start_date` | `VARCHAR` | Value of the OSM tag [`start_date`](https://wiki.openstreetmap.org/wiki/Key:start_date), copied verbatim. |
| `access` | `VARCHAR` | Value of the OSM tag [`access`](https://wiki.openstreetmap.org/wiki/Key:access), copied verbatim. |
| `wheelchair` | `VARCHAR` | Value of the OSM tag [`wheelchair`](https://wiki.openstreetmap.org/wiki/Key:wheelchair), copied verbatim. |
| `version` | `UINTEGER` | Version number of the OSM element in this snapshot; it goes up by one with each edit. |
| `timestamp` | `TIMESTAMP WITH TIME ZONE` | UTC time of the last edit to the OSM element in this snapshot. |
| `bbox` | `STRUCT(xmin FLOAT, ymin FLOAT, xmax FLOAT, ymax FLOAT)` | Bounding box of `geometry` as float32 xmin, ymin, xmax, ymax. Layercake writes it so a reader can skip row groups with a bbox filter before it decodes any geometry. |
| `geometry` | `GEOMETRY('OGC:CRS84')` | Feature geometry, WKB, in OGC:CRS84 (longitude, latitude). Built by duckdb-osmium from the OSM element: a node is a Point, a way a LineString or a (Multi)Polygon, a multipolygon relation a (Multi)Polygon. Can be NULL when geometry construction failed (Layercake v0.4.0). |

## Overview map and styles

Layercake publishes no tiles, and planet-scale tiles of the full features are out of scope here. The
collection's `overview.pmtiles` is a derived density grid instead: 714,899,590 features counted into square
cells, 2.0° / 0.5° / 0.125° / 0.03125° for zoom bands
0–2, 3–4, 5–6, 7–8
(4,937, 48,773, 396,116, 2,400,194 cells). It is rebuilt with each upstream rebuild by
`tools/overview.py`. Above zoom 8 the browser overzooms the finest cells; to see features, query the
GeoParquet.

| Style | Shows | How to read it |
|---|---|---|
| `styles/density.json` | Buildings per square kilometre (default) | Features per km² in each grid cell, in 6 classes cut near the 20th, 40th, 60th, 80th and 95th percentiles of the coarsest (2°) grid, so cells read darker as you zoom in to the finer grids. A feature counts in the cell that holds the centre of its bounding box. Density reflects mapping effort as much as the world: see the known limitations. |
| `styles/edit-recency.json` | Mean year of last edit | The mean `timestamp` of the cell's features, as a year: red where the features were last touched before 2012, blue where they were edited since 2024. Old does not mean wrong, but it marks where nobody has checked the map in a long time. |
| `styles/share.json` | Share of buildings with a specific type | The fraction of the cell's buildings whose `building` tag names a type (`house`, `apartments`, `industrial` and so on) instead of the generic `building=yes`. Traced and imported footprints are mostly `yes`; a high share marks places where mappers surveyed what the buildings are. |

## Known limitations

- OpenStreetMap is mapped by volunteers. Coverage and detail vary by place and by mapper, and Layercake
  applies no quality checks; the density map shows mapping effort as much as what is on the ground.
- Tag values are free text. Expect synonyms, typos and [skunked tags](https://wiki.openstreetmap.org/wiki/Skunked_tag).
- 1,032 rows have no geometry (Layercake v0.4.0 keeps an element whose geometry failed to build) and are
  absent from the overview grid.
- Layercake is marked experimental upstream, and its schema has changed between releases
  ([changelog](https://github.com/osmus/layercake/blob/main/CHANGELOG.md)). The column list on this page is re-read from the
  file after every rebuild.

## License and attribution

The data is © OpenStreetMap contributors and available under the
[Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/) ([OSM copyright page](https://www.openstreetmap.org/copyright)). Layercake's README says its extracts
are subject to the same license. In short:

- **Attribute.** Credit "© OpenStreetMap contributors" wherever you use the data or show a map made from it.
- **Share alike.** If you publicly use an adapted database (for example a filtered or joined copy of this
  layer), you must offer that database under the ODbL.
- **Keep open.** If you distribute the database with technical restrictions, also offer a copy without them.
- A *produced work* such as a map image or a chart may be under any licence, but it must still carry the
  attribution and say that it was made from an ODbL database; see the OSM Foundation's
  [produced work guideline](https://osmfoundation.org/wiki/Licence/Community_Guidelines/Produced_Work_-_Guideline).

The overview tiles are a derived database and are published here under the ODbL as well.

## Provenance

- Source: [Layercake Buildings page](https://layercake.openstreetmap.us/layers/buildings/), file
  `https://data.openstreetmap.us/layercake/buildings.parquet`, built by [osmus/layercake](https://github.com/osmus/layercake) from the OSM planet file.
- This catalog reads the file in place. `tools/measure.py` computes the sha256 from the full bytes and reads
  the row count, schema, bounding box and the `timestamp` range from the Parquet footer and row-group
  statistics. `tools/overview.py` builds the density grid. Nothing in the file is changed or copied.
- Maintainer: Portolan Mirrors, nissim@radiant.earth. Issues: [https://github.com/portolan-mirrors/osm-layercake/issues](https://github.com/portolan-mirrors/osm-layercake/issues).
