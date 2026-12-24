# OpenStreetMap Wetlands

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/osm-layercake/wetlands/collection.json) · [Source repository](https://github.com/portolan-mirrors/osm-layercake) · [Report a problem](https://github.com/portolan-mirrors/osm-layercake/issues) · [Hosting page](https://source.coop/portolan-mirrors/osm-layercake)

Areas of land that are permanently or seasonally saturated with water, from [OpenStreetMap](https://www.openstreetmap.org/copyright): 5,200,610 features in one planet-wide GeoParquet file from [Layercake](https://layercake.openstreetmap.us/), the thematic extracts that [OpenStreetMap US](https://openstreetmap.us/) builds from the OSM planet file. The file stays at data.openstreetmap.us and is replaced in place when Layercake rebuilds; this collection links it, re-measures its size, checksum, row count and schema after each rebuild, and adds a feature-density overview map. The columns expose OSM tags alongside element metadata, geometry and a few derived fields; the schema says which is which. The current file holds edits up to 2026-12-03. Licensed under the [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/): credit "© OpenStreetMap contributors" and share adapted databases alike.

Agents and anyone writing queries: read [AGENTS.md](AGENTS.md) first.

## What a row is

One row is one OpenStreetMap element. Every OSM node or area tagged `natural=wetland`. The rule is the `WHERE` clause of
[`sql/wetlands.sql`](https://github.com/osmus/layercake/blob/613790e2de2cfd071511cd91655f5b103681c9a6/sql/wetlands.sql) in the Layercake repository.
Geometry types in the file: Point, Polygon, MultiPolygon.

## This snapshot

| | |
|---|---|
| Rows | 5,200,610 |
| File size | 2,636,041,157 bytes (2.5 GiB) |
| Row groups | 43 |
| Newest edit in the file | 2026-12-03T12:53:31Z |
| Oldest last-edit in the file | 2008-12-06T16:59:35Z |
| File written by Layercake (Last-Modified) | 2026-12-13T15:29:58Z |
| Measured by this catalog | 2026-12-24T22:49:18Z |
| sha256 multihash | `1220df2b266abc1981e22fdae957e41b7dc369582cb1d092938afbbd4430cc020754` |

The file is a **moving snapshot**. OpenStreetMap US rebuilds Layercake from a newer planet file and
overwrites `wetlands.parquet` at the same URL, with no archive of earlier builds. A query run today and the
same query next month can return different rows. This catalog's sync checks the file's ETag every day and,
after a rebuild, re-measures everything in the table above and rewrites this page; between a rebuild and the
next sync the size and checksum here describe the previous file. To pin a result, download the file and
record its checksum. The publisher states no rebuild schedule.

## Quick start

DuckDB 2.0 or newer reads the file straight from its URL with HTTP range requests. A filter on the `bbox`
struct column lets DuckDB skip row groups, so a city-sized query reads megabytes, not the whole file.

```sql
-- Wetland types in the Okavango Delta
SELECT coalesce(wetland, 'not specified') AS wetland, count(*) AS features
FROM read_parquet('https://data.openstreetmap.us/layercake/wetlands.parquet')
WHERE bbox.xmin BETWEEN 22.0 AND 24.0 AND bbox.ymin BETWEEN -20.0 AND -18.5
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
| `wetland` | `VARCHAR` | Value of the OSM tag [`wetland`](https://wiki.openstreetmap.org/wiki/Key:wetland), copied verbatim. |
| `name` | `VARCHAR[]` | Value of the OSM tag [`name`](https://wiki.openstreetmap.org/wiki/Key:name), split on `;` into a list of trimmed values (OSM's multi-value separator). |
| `names` | `MAP(VARCHAR, VARCHAR[])` | Every `name:*` tag as a map from the key suffix to the value split on `;`. For `name:*` name tags the suffix is usually a language code: `name:fr` becomes key `fr`. See [`name`](https://wiki.openstreetmap.org/wiki/Key:name). |
| `salt` | `VARCHAR` | Value of the OSM tag [`salt`](https://wiki.openstreetmap.org/wiki/Key:salt), copied verbatim. |
| `tidal` | `VARCHAR` | Value of the OSM tag [`tidal`](https://wiki.openstreetmap.org/wiki/Key:tidal), copied verbatim. |
| `intermittent` | `VARCHAR` | Value of the OSM tag [`intermittent`](https://wiki.openstreetmap.org/wiki/Key:intermittent), copied verbatim. |
| `seasonal` | `VARCHAR[]` | Value of the OSM tag [`seasonal`](https://wiki.openstreetmap.org/wiki/Key:seasonal), split on `;` into a list of trimmed values (OSM's multi-value separator). |
| `surface` | `VARCHAR` | Value of the OSM tag [`surface`](https://wiki.openstreetmap.org/wiki/Key:surface), copied verbatim. |
| `crop` | `VARCHAR[]` | Value of the OSM tag [`crop`](https://wiki.openstreetmap.org/wiki/Key:crop), split on `;` into a list of trimmed values (OSM's multi-value separator). |
| `managed` | `VARCHAR` | Value of the OSM tag [`managed`](https://wiki.openstreetmap.org/wiki/Key:managed), copied verbatim. |
| `wikidata` | `VARCHAR` | Value of the OSM tag [`wikidata`](https://wiki.openstreetmap.org/wiki/Key:wikidata), copied verbatim. |
| `source` | `VARCHAR` | Value of the OSM tag [`source`](https://wiki.openstreetmap.org/wiki/Key:source), copied verbatim. |
| `version` | `UINTEGER` | Version number of the OSM element in this snapshot; it goes up by one with each edit. |
| `timestamp` | `TIMESTAMP WITH TIME ZONE` | UTC time of the last edit to the OSM element in this snapshot. |
| `bbox` | `STRUCT(xmin FLOAT, ymin FLOAT, xmax FLOAT, ymax FLOAT)` | Bounding box of `geometry` as float32 xmin, ymin, xmax, ymax. Layercake writes it so a reader can skip row groups with a bbox filter before it decodes any geometry. |
| `geometry` | `GEOMETRY('OGC:CRS84')` | Feature geometry, WKB, in OGC:CRS84 (longitude, latitude). Built by duckdb-osmium from the OSM element: a node is a Point, a way a LineString or a (Multi)Polygon, a multipolygon relation a (Multi)Polygon. Can be NULL when geometry construction failed (Layercake v0.4.0). |

## Overview map and styles

Layercake publishes no tiles, and planet-scale tiles of the full features are out of scope here. The
collection's `overview.pmtiles` is a derived density grid instead: 5,200,136 features counted into square
cells, 2.0° / 0.5° / 0.125° / 0.03125° for zoom bands
0–2, 3–4, 5–6, 7–8
(4,262, 31,065, 185,658, 965,371 cells). It is rebuilt with each upstream rebuild by
`tools/overview.py`. Above zoom 8 the browser overzooms the finest cells; to see features, query the
GeoParquet.

| Style | Shows | How to read it |
|---|---|---|
| `styles/density.json` | Wetlands per square kilometre (default) | Features per km² in each grid cell, in 6 classes cut near the 20th, 40th, 60th, 80th and 95th percentiles of the coarsest (2°) grid, so cells read darker as you zoom in to the finer grids. A feature counts in the cell that holds the centre of its bounding box. Density reflects mapping effort as much as the world: see the known limitations. |
| `styles/edit-recency.json` | Mean year of last edit | The mean `timestamp` of the cell's features, as a year: red where the features were last touched before 2012, blue where they were edited since 2024. Old does not mean wrong, but it marks where nobody has checked the map in a long time. |
| `styles/dominant-type.json` | Most common wetland type | The `wetland` value most common among the cell's wetlands; `not specified` where the feature has `natural=wetland` and no `wetland` tag. Values outside the legend are pooled as `other` before the most common is chosen. |

## Known limitations

- OpenStreetMap is mapped by volunteers. Coverage and detail vary by place and by mapper, and Layercake
  applies no quality checks; the density map shows mapping effort as much as what is on the ground.
- Tag values are free text. Expect synonyms, typos and [skunked tags](https://wiki.openstreetmap.org/wiki/Skunked_tag).
- 474 rows have no geometry (Layercake v0.4.0 keeps an element whose geometry failed to build) and are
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

- Source: [Layercake Wetlands page](https://layercake.openstreetmap.us/layers/wetlands/), file
  `https://data.openstreetmap.us/layercake/wetlands.parquet`, built by [osmus/layercake](https://github.com/osmus/layercake) from the OSM planet file.
- This catalog reads the file in place. `tools/measure.py` computes the sha256 from the full bytes and reads
  the row count, schema, bounding box and the `timestamp` range from the Parquet footer and row-group
  statistics. `tools/overview.py` builds the density grid. Nothing in the file is changed or copied.
- Maintainer: Portolan Mirrors, nissim@radiant.earth. Issues: [https://github.com/portolan-mirrors/osm-layercake/issues](https://github.com/portolan-mirrors/osm-layercake/issues).
