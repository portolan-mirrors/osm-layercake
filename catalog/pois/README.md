# OpenStreetMap Points of interest

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/osm-layercake/pois/collection.json) · [Source repository](https://github.com/portolan-mirrors/osm-layercake) · [Report a problem](https://github.com/portolan-mirrors/osm-layercake/issues) · [Hosting page](https://source.coop/portolan-mirrors/osm-layercake)

Points of interest: businesses, tourist attractions, and other places people go, from [OpenStreetMap](https://www.openstreetmap.org/copyright): 63,095,072 features in one planet-wide GeoParquet file from [Layercake](https://layercake.openstreetmap.us/), the thematic extracts that [OpenStreetMap US](https://openstreetmap.us/) builds from the OSM planet file. The file stays at data.openstreetmap.us and is replaced in place when Layercake rebuilds; this collection links it, re-measures its size, checksum, row count and schema after each rebuild, and adds a feature-density overview map. The columns expose OSM tags alongside element metadata, geometry and a few derived fields; the schema says which is which. The current file holds edits up to 2026-12-03. Licensed under the [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/): credit "© OpenStreetMap contributors" and share adapted databases alike.

Agents and anyone writing queries: read [AGENTS.md](AGENTS.md) first.

## What a row is

One row is one OpenStreetMap element. Every OSM node or area that carries at least one of twelve top-level tags: `amenity`, `attraction`, `club`, `craft`, `education`, `healthcare`, `historic` (excluding `historic=yes` and `historic=no`), `leisure`, `office`, `playground`, `shop` or `tourism`. The rule is the `WHERE` clause of
[`sql/pois.sql`](https://github.com/osmus/layercake/blob/613790e2de2cfd071511cd91655f5b103681c9a6/sql/pois.sql) in the Layercake repository.
Geometry types in the file: Point, Polygon, MultiPolygon.

## This snapshot

| | |
|---|---|
| Rows | 63,095,072 |
| File size | 4,764,650,109 bytes (4.4 GiB) |
| Row groups | 514 |
| Newest edit in the file | 2026-12-03T12:59:17Z |
| Oldest last-edit in the file | 2006-06-03T23:38:56Z |
| File written by Layercake (Last-Modified) | 2026-12-13T15:28:56Z |
| Measured by this catalog | 2026-12-24T22:22:45Z |
| sha256 multihash | `1220ba1c1679dd8e1dc8d8ffe2ee23310582600ffa65375e0c6cb2453c8a2ee96bdd` |

The file is a **moving snapshot**. OpenStreetMap US rebuilds Layercake from a newer planet file and
overwrites `pois.parquet` at the same URL, with no archive of earlier builds. A query run today and the
same query next month can return different rows. This catalog's sync checks the file's ETag every day and,
after a rebuild, re-measures everything in the table above and rewrites this page; between a rebuild and the
next sync the size and checksum here describe the previous file. To pin a result, download the file and
record its checksum. The publisher states no rebuild schedule.

## Quick start

DuckDB 2.0 or newer reads the file straight from its URL with HTTP range requests. A filter on the `bbox`
struct column lets DuckDB skip row groups, so a city-sized query reads megabytes, not the whole file.

```sql
-- The most common amenities in central Lisbon
SELECT amenity, count(*) AS places
FROM read_parquet('https://data.openstreetmap.us/layercake/pois.parquet')
WHERE bbox.xmin BETWEEN -9.16 AND -9.12 AND bbox.ymin BETWEEN 38.70 AND 38.73
  AND amenity IS NOT NULL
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
| `amenity` | `VARCHAR` | Value of the OSM tag [`amenity`](https://wiki.openstreetmap.org/wiki/Key:amenity), copied verbatim. |
| `attraction` | `VARCHAR` | Value of the OSM tag [`attraction`](https://wiki.openstreetmap.org/wiki/Key:attraction), copied verbatim. |
| `club` | `VARCHAR` | Value of the OSM tag [`club`](https://wiki.openstreetmap.org/wiki/Key:club), copied verbatim. |
| `craft` | `VARCHAR` | Value of the OSM tag [`craft`](https://wiki.openstreetmap.org/wiki/Key:craft), copied verbatim. |
| `education` | `VARCHAR` | Value of the OSM tag [`education`](https://wiki.openstreetmap.org/wiki/Key:education), copied verbatim. |
| `healthcare` | `VARCHAR` | Value of the OSM tag [`healthcare`](https://wiki.openstreetmap.org/wiki/Key:healthcare), copied verbatim. |
| `historic` | `VARCHAR` | Value of the OSM tag [`historic`](https://wiki.openstreetmap.org/wiki/Key:historic), copied verbatim. |
| `leisure` | `VARCHAR` | Value of the OSM tag [`leisure`](https://wiki.openstreetmap.org/wiki/Key:leisure), copied verbatim. |
| `office` | `VARCHAR` | Value of the OSM tag [`office`](https://wiki.openstreetmap.org/wiki/Key:office), copied verbatim. |
| `playground` | `VARCHAR` | Value of the OSM tag [`playground`](https://wiki.openstreetmap.org/wiki/Key:playground), copied verbatim. |
| `shop` | `VARCHAR` | Value of the OSM tag [`shop`](https://wiki.openstreetmap.org/wiki/Key:shop), copied verbatim. |
| `tourism` | `VARCHAR` | Value of the OSM tag [`tourism`](https://wiki.openstreetmap.org/wiki/Key:tourism), copied verbatim. |
| `landuse` | `VARCHAR` | Value of the OSM tag [`landuse`](https://wiki.openstreetmap.org/wiki/Key:landuse), copied verbatim. |
| `natural` | `VARCHAR` | Value of the OSM tag [`natural`](https://wiki.openstreetmap.org/wiki/Key:natural), copied verbatim. |
| `name` | `VARCHAR[]` | Value of the OSM tag [`name`](https://wiki.openstreetmap.org/wiki/Key:name), split on `;` into a list of trimmed values (OSM's multi-value separator). |
| `names` | `MAP(VARCHAR, VARCHAR[])` | Every `name:*` tag as a map from the key suffix to the value split on `;`. For `name:*` name tags the suffix is usually a language code: `name:fr` becomes key `fr`. See [`name`](https://wiki.openstreetmap.org/wiki/Key:name). |
| `official_name` | `VARCHAR[]` | Value of the OSM tag [`official_name`](https://wiki.openstreetmap.org/wiki/Key:official_name), split on `;` into a list of trimmed values (OSM's multi-value separator). |
| `official_names` | `MAP(VARCHAR, VARCHAR[])` | Every `official_name:*` tag as a map from the key suffix to the value split on `;`. For `official_name:*` name tags the suffix is usually a language code: `official_name:fr` becomes key `fr`. See [`official_name`](https://wiki.openstreetmap.org/wiki/Key:official_name). |
| `old_name` | `VARCHAR[]` | Value of the OSM tag [`old_name`](https://wiki.openstreetmap.org/wiki/Key:old_name), split on `;` into a list of trimmed values (OSM's multi-value separator). |
| `old_names` | `MAP(VARCHAR, VARCHAR[])` | Every `old_name:*` tag as a map from the key suffix to the value split on `;`. For `old_name:*` name tags the suffix is usually a language code: `old_name:fr` becomes key `fr`. See [`old_name`](https://wiki.openstreetmap.org/wiki/Key:old_name). |
| `alt_name` | `VARCHAR[]` | Value of the OSM tag [`alt_name`](https://wiki.openstreetmap.org/wiki/Key:alt_name), split on `;` into a list of trimmed values (OSM's multi-value separator). |
| `alt_names` | `MAP(VARCHAR, VARCHAR[])` | Every `alt_name:*` tag as a map from the key suffix to the value split on `;`. For `alt_name:*` name tags the suffix is usually a language code: `alt_name:fr` becomes key `fr`. See [`alt_name`](https://wiki.openstreetmap.org/wiki/Key:alt_name). |
| `short_name` | `VARCHAR[]` | Value of the OSM tag [`short_name`](https://wiki.openstreetmap.org/wiki/Key:short_name), split on `;` into a list of trimmed values (OSM's multi-value separator). |
| `short_names` | `MAP(VARCHAR, VARCHAR[])` | Every `short_name:*` tag as a map from the key suffix to the value split on `;`. For `short_name:*` name tags the suffix is usually a language code: `short_name:fr` becomes key `fr`. See [`short_name`](https://wiki.openstreetmap.org/wiki/Key:short_name). |
| `brand` | `VARCHAR` | Value of the OSM tag [`brand`](https://wiki.openstreetmap.org/wiki/Key:brand), copied verbatim. |
| `brand:wikidata` | `VARCHAR` | Value of the OSM tag [`brand:wikidata`](https://wiki.openstreetmap.org/wiki/Key:brand:wikidata), copied verbatim. |
| `operator` | `VARCHAR` | Value of the OSM tag [`operator`](https://wiki.openstreetmap.org/wiki/Key:operator), copied verbatim. |
| `operator:wikidata` | `VARCHAR` | Value of the OSM tag [`operator:wikidata`](https://wiki.openstreetmap.org/wiki/Key:operator:wikidata), copied verbatim. |
| `phone` | `VARCHAR` | Value of the OSM tag [`phone`](https://wiki.openstreetmap.org/wiki/Key:phone), copied verbatim. |
| `email` | `VARCHAR` | Value of the OSM tag [`email`](https://wiki.openstreetmap.org/wiki/Key:email), copied verbatim. |
| `website` | `VARCHAR` | Value of the OSM tag [`website`](https://wiki.openstreetmap.org/wiki/Key:website), copied verbatim. |
| `wikidata` | `VARCHAR` | Value of the OSM tag [`wikidata`](https://wiki.openstreetmap.org/wiki/Key:wikidata), copied verbatim. |
| `wikipedia` | `VARCHAR` | Value of the OSM tag [`wikipedia`](https://wiki.openstreetmap.org/wiki/Key:wikipedia), copied verbatim. |
| `access` | `VARCHAR` | Value of the OSM tag [`access`](https://wiki.openstreetmap.org/wiki/Key:access), copied verbatim. |
| `bar` | `VARCHAR` | Value of the OSM tag [`bar`](https://wiki.openstreetmap.org/wiki/Key:bar), copied verbatim. |
| `bicycle_parking` | `VARCHAR` | Value of the OSM tag [`bicycle_parking`](https://wiki.openstreetmap.org/wiki/Key:bicycle_parking), copied verbatim. |
| `building` | `VARCHAR` | Value of the OSM tag [`building`](https://wiki.openstreetmap.org/wiki/Key:building), copied verbatim. |
| `check_date` | `VARCHAR` | Value of the OSM tag [`check_date`](https://wiki.openstreetmap.org/wiki/Key:check_date), copied verbatim. |
| `check_dates` | `MAP(VARCHAR, VARCHAR)` | Every `check_date:*` tag as a map from the key suffix to the raw value: `check_date:x` becomes key `x`. See [`check_date`](https://wiki.openstreetmap.org/wiki/Key:check_date). |
| `cuisine` | `VARCHAR[]` | Value of the OSM tag [`cuisine`](https://wiki.openstreetmap.org/wiki/Key:cuisine), split on `;` into a list of trimmed values (OSM's multi-value separator). |
| `foods` | `MAP(VARCHAR, VARCHAR)` | Every `food:*` tag as a map from the key suffix to the raw value: `food:x` becomes key `x`. See [`food`](https://wiki.openstreetmap.org/wiki/Key:food). |
| `drinks` | `MAP(VARCHAR, VARCHAR)` | Every `drink:*` tag as a map from the key suffix to the raw value: `drink:x` becomes key `x`. See [`drink`](https://wiki.openstreetmap.org/wiki/Key:drink). |
| `diets` | `MAP(VARCHAR, VARCHAR)` | Every `diet:*` tag as a map from the key suffix to the raw value: `diet:x` becomes key `x`. See [`diet`](https://wiki.openstreetmap.org/wiki/Key:diet). |
| `denomination` | `VARCHAR` | Value of the OSM tag [`denomination`](https://wiki.openstreetmap.org/wiki/Key:denomination), copied verbatim. |
| `description` | `VARCHAR` | Value of the OSM tag [`description`](https://wiki.openstreetmap.org/wiki/Key:description), copied verbatim. |
| `emergency` | `VARCHAR` | Value of the OSM tag [`emergency`](https://wiki.openstreetmap.org/wiki/Key:emergency), copied verbatim. |
| `fountain` | `VARCHAR` | Value of the OSM tag [`fountain`](https://wiki.openstreetmap.org/wiki/Key:fountain), copied verbatim. |
| `healthcare:speciality` | `VARCHAR` | Value of the OSM tag [`healthcare:speciality`](https://wiki.openstreetmap.org/wiki/Key:healthcare:speciality), copied verbatim. |
| `heritage` | `VARCHAR` | Value of the OSM tag [`heritage`](https://wiki.openstreetmap.org/wiki/Key:heritage), copied verbatim. |
| `nursery` | `VARCHAR` | Value of the OSM tag [`nursery`](https://wiki.openstreetmap.org/wiki/Key:nursery), copied verbatim. |
| `opening_hours` | `VARCHAR` | Value of the OSM tag [`opening_hours`](https://wiki.openstreetmap.org/wiki/Key:opening_hours), copied verbatim. |
| `preschool` | `VARCHAR` | Value of the OSM tag [`preschool`](https://wiki.openstreetmap.org/wiki/Key:preschool), copied verbatim. |
| `recycling_type` | `VARCHAR` | Value of the OSM tag [`recycling_type`](https://wiki.openstreetmap.org/wiki/Key:recycling_type), copied verbatim. |
| `religion` | `VARCHAR` | Value of the OSM tag [`religion`](https://wiki.openstreetmap.org/wiki/Key:religion), copied verbatim. |
| `self_service` | `VARCHAR` | Value of the OSM tag [`self_service`](https://wiki.openstreetmap.org/wiki/Key:self_service), copied verbatim. |
| `shelter` | `VARCHAR` | Value of the OSM tag [`shelter`](https://wiki.openstreetmap.org/wiki/Key:shelter), copied verbatim. |
| `social_facility` | `VARCHAR` | Value of the OSM tag [`social_facility`](https://wiki.openstreetmap.org/wiki/Key:social_facility), copied verbatim. |
| `social_facility:for` | `VARCHAR` | Value of the OSM tag [`social_facility:for`](https://wiki.openstreetmap.org/wiki/Key:social_facility:for), copied verbatim. |
| `source` | `VARCHAR` | Value of the OSM tag [`source`](https://wiki.openstreetmap.org/wiki/Key:source), copied verbatim. |
| `sport` | `VARCHAR` | Value of the OSM tag [`sport`](https://wiki.openstreetmap.org/wiki/Key:sport), copied verbatim. |
| `wheelchair` | `VARCHAR` | Value of the OSM tag [`wheelchair`](https://wiki.openstreetmap.org/wiki/Key:wheelchair), copied verbatim. |
| `version` | `UINTEGER` | Version number of the OSM element in this snapshot; it goes up by one with each edit. |
| `timestamp` | `TIMESTAMP WITH TIME ZONE` | UTC time of the last edit to the OSM element in this snapshot. |
| `bbox` | `STRUCT(xmin FLOAT, ymin FLOAT, xmax FLOAT, ymax FLOAT)` | Bounding box of `geometry` as float32 xmin, ymin, xmax, ymax. Layercake writes it so a reader can skip row groups with a bbox filter before it decodes any geometry. |
| `geometry` | `GEOMETRY('OGC:CRS84')` | Feature geometry, WKB, in OGC:CRS84 (longitude, latitude). Built by duckdb-osmium from the OSM element: a node is a Point, a way a LineString or a (Multi)Polygon, a multipolygon relation a (Multi)Polygon. Can be NULL when geometry construction failed (Layercake v0.4.0). |

## Overview map and styles

Layercake publishes no tiles, and planet-scale tiles of the full features are out of scope here. The
collection's `overview.pmtiles` is a derived density grid instead: 63,094,640 features counted into square
cells, 2.0° / 0.5° / 0.125° / 0.03125° for zoom bands
0–2, 3–4, 5–6, 7–8
(4,879, 45,621, 351,071, 1,750,279 cells). It is rebuilt with each upstream rebuild by
`tools/overview.py`. Above zoom 8 the browser overzooms the finest cells; to see features, query the
GeoParquet.

| Style | Shows | How to read it |
|---|---|---|
| `styles/density.json` | Points of interest per square kilometre (default) | Features per km² in each grid cell, in 6 classes cut near the 20th, 40th, 60th, 80th and 95th percentiles of the coarsest (2°) grid, so cells read darker as you zoom in to the finer grids. A feature counts in the cell that holds the centre of its bounding box. Density reflects mapping effort as much as the world: see the known limitations. |
| `styles/edit-recency.json` | Mean year of last edit | The mean `timestamp` of the cell's features, as a year: red where the features were last touched before 2012, blue where they were edited since 2024. Old does not mean wrong, but it marks where nobody has checked the map in a long time. |
| `styles/dominant-kind.json` | Most common POI key | Which top-level key is most common among the cell's POIs. A POI with several keys counts once, under the first of amenity, shop, tourism, leisure, historic (other than `yes` or `no`), office, craft, healthcare; `other` covers attraction, club, education and playground. Values outside the legend are pooled as `other` before the most common is chosen. |

## Known limitations

- OpenStreetMap is mapped by volunteers. Coverage and detail vary by place and by mapper, and Layercake
  applies no quality checks; the density map shows mapping effort as much as what is on the ground.
- Tag values are free text. Expect synonyms, typos and [skunked tags](https://wiki.openstreetmap.org/wiki/Skunked_tag).
- 432 rows have no geometry (Layercake v0.4.0 keeps an element whose geometry failed to build) and are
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

- Source: [Layercake Points of interest page](https://layercake.openstreetmap.us/layers/pois/), file
  `https://data.openstreetmap.us/layercake/pois.parquet`, built by [osmus/layercake](https://github.com/osmus/layercake) from the OSM planet file.
- This catalog reads the file in place. `tools/measure.py` computes the sha256 from the full bytes and reads
  the row count, schema, bounding box and the `timestamp` range from the Parquet footer and row-group
  statistics. `tools/overview.py` builds the density grid. Nothing in the file is changed or copied.
- Maintainer: Portolan Mirrors, nissim@radiant.earth. Issues: [https://github.com/portolan-mirrors/osm-layercake/issues](https://github.com/portolan-mirrors/osm-layercake/issues).
