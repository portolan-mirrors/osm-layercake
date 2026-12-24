# OpenStreetMap Addresses

[Open in data browser](https://browser.portolan-sdi.org/#/external/data.source.coop/portolan-mirrors/osm-layercake/addresses/collection.json) · [Source repository](https://github.com/portolan-mirrors/osm-layercake) · [Report a problem](https://github.com/portolan-mirrors/osm-layercake/issues) · [Hosting page](https://source.coop/portolan-mirrors/osm-layercake)

Address information for buildings, businesses, and other facilities, from [OpenStreetMap](https://www.openstreetmap.org/copyright): 187,177,911 features in one planet-wide GeoParquet file from [Layercake](https://layercake.openstreetmap.us/), the thematic extracts that [OpenStreetMap US](https://openstreetmap.us/) builds from the OSM planet file. The file stays at data.openstreetmap.us and is replaced in place when Layercake rebuilds; this collection links it, re-measures its size, checksum, row count and schema after each rebuild, and adds a feature-density overview map. The columns expose OSM tags alongside element metadata, geometry and a few derived fields; the schema says which is which. The current file holds edits up to 2026-12-03. Licensed under the [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/): credit "© OpenStreetMap contributors" and share adapted databases alike.

Agents and anyone writing queries: read [AGENTS.md](AGENTS.md) first.

## What a row is

One row is one OpenStreetMap element. Every OSM node or area that carries `addr:housenumber` or `addr:housename`. An area is reduced to one point inside it with `ST_PointOnSurface`, so the layer is all points. The rule is the `WHERE` clause of
[`sql/addresses.sql`](https://github.com/osmus/layercake/blob/613790e2de2cfd071511cd91655f5b103681c9a6/sql/addresses.sql) in the Layercake repository.
Geometry types in the file: Point.

## This snapshot

| | |
|---|---|
| Rows | 187,177,911 |
| File size | 5,359,058,294 bytes (5.0 GiB) |
| Row groups | 1,524 |
| Newest edit in the file | 2026-12-03T12:59:17Z |
| Oldest last-edit in the file | 2008-05-05T15:21:18Z |
| File written by Layercake (Last-Modified) | 2026-12-13T15:26:03Z |
| Measured by this catalog | 2026-12-24T22:22:35Z |
| sha256 multihash | `12204be885d93be047ca73b716603cee509b42404ebcb91e24e3214c84a923772dfb` |

The file is a **moving snapshot**. OpenStreetMap US rebuilds Layercake from a newer planet file and
overwrites `addresses.parquet` at the same URL, with no archive of earlier builds. A query run today and the
same query next month can return different rows. This catalog's sync checks the file's ETag every day and,
after a rebuild, re-measures everything in the table above and rewrites this page; between a rebuild and the
next sync the size and checksum here describe the previous file. To pin a result, download the file and
record its checksum. The publisher states no rebuild schedule.

## Quick start

DuckDB 2.0 or newer reads the file straight from its URL with HTTP range requests. A filter on the `bbox`
struct column lets DuckDB skip row groups, so a city-sized query reads megabytes, not the whole file.

```sql
-- Addresses in central Amsterdam, by postcode, from the bbox column alone
SELECT "addr:postcode" AS postcode, count(*) AS addresses
FROM read_parquet('https://data.openstreetmap.us/layercake/addresses.parquet')
WHERE bbox.xmin BETWEEN 4.88 AND 4.91 AND bbox.ymin BETWEEN 52.36 AND 52.38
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
| `addr:housenumber` | `VARCHAR` | Value of the OSM tag [`addr:housenumber`](https://wiki.openstreetmap.org/wiki/Key:addr:housenumber), copied verbatim. |
| `addr:housename` | `VARCHAR` | Value of the OSM tag [`addr:housename`](https://wiki.openstreetmap.org/wiki/Key:addr:housename), copied verbatim. |
| `addr:conscriptionnumber` | `VARCHAR` | Value of the OSM tag [`addr:conscriptionnumber`](https://wiki.openstreetmap.org/wiki/Key:addr:conscriptionnumber), copied verbatim. |
| `addr:streetnumber` | `VARCHAR` | Value of the OSM tag [`addr:streetnumber`](https://wiki.openstreetmap.org/wiki/Key:addr:streetnumber), copied verbatim. |
| `addr:provisionalnumber` | `VARCHAR` | Value of the OSM tag [`addr:provisionalnumber`](https://wiki.openstreetmap.org/wiki/Key:addr:provisionalnumber), copied verbatim. |
| `addr:flats` | `VARCHAR` | Value of the OSM tag [`addr:flats`](https://wiki.openstreetmap.org/wiki/Key:addr:flats), copied verbatim. |
| `addr:unit` | `VARCHAR` | Value of the OSM tag [`addr:unit`](https://wiki.openstreetmap.org/wiki/Key:addr:unit), copied verbatim. |
| `addr:floor` | `VARCHAR` | Value of the OSM tag [`addr:floor`](https://wiki.openstreetmap.org/wiki/Key:addr:floor), copied verbatim. |
| `addr:door` | `VARCHAR` | Value of the OSM tag [`addr:door`](https://wiki.openstreetmap.org/wiki/Key:addr:door), copied verbatim. |
| `addr:street` | `VARCHAR` | Value of the OSM tag [`addr:street`](https://wiki.openstreetmap.org/wiki/Key:addr:street), copied verbatim. |
| `addr:place` | `VARCHAR` | Value of the OSM tag [`addr:place`](https://wiki.openstreetmap.org/wiki/Key:addr:place), copied verbatim. |
| `addr:city` | `VARCHAR` | Value of the OSM tag [`addr:city`](https://wiki.openstreetmap.org/wiki/Key:addr:city), copied verbatim. |
| `addr:postcode` | `VARCHAR` | Value of the OSM tag [`addr:postcode`](https://wiki.openstreetmap.org/wiki/Key:addr:postcode), copied verbatim. |
| `addr:hamlet` | `VARCHAR` | Value of the OSM tag [`addr:hamlet`](https://wiki.openstreetmap.org/wiki/Key:addr:hamlet), copied verbatim. |
| `addr:district` | `VARCHAR` | Value of the OSM tag [`addr:district`](https://wiki.openstreetmap.org/wiki/Key:addr:district), copied verbatim. |
| `addr:suburb` | `VARCHAR` | Value of the OSM tag [`addr:suburb`](https://wiki.openstreetmap.org/wiki/Key:addr:suburb), copied verbatim. |
| `addr:neighbourhood` | `VARCHAR` | Value of the OSM tag [`addr:neighbourhood`](https://wiki.openstreetmap.org/wiki/Key:addr:neighbourhood), copied verbatim. |
| `addr:quarter` | `VARCHAR` | Value of the OSM tag [`addr:quarter`](https://wiki.openstreetmap.org/wiki/Key:addr:quarter), copied verbatim. |
| `addr:block_number` | `VARCHAR` | Value of the OSM tag [`addr:block_number`](https://wiki.openstreetmap.org/wiki/Key:addr:block_number), copied verbatim. |
| `addr:block` | `VARCHAR` | Value of the OSM tag [`addr:block`](https://wiki.openstreetmap.org/wiki/Key:addr:block), copied verbatim. |
| `addr:village` | `VARCHAR` | Value of the OSM tag [`addr:village`](https://wiki.openstreetmap.org/wiki/Key:addr:village), copied verbatim. |
| `addr:town` | `VARCHAR` | Value of the OSM tag [`addr:town`](https://wiki.openstreetmap.org/wiki/Key:addr:town), copied verbatim. |
| `addr:subdistrict` | `VARCHAR` | Value of the OSM tag [`addr:subdistrict`](https://wiki.openstreetmap.org/wiki/Key:addr:subdistrict), copied verbatim. |
| `addr:county` | `VARCHAR` | Value of the OSM tag [`addr:county`](https://wiki.openstreetmap.org/wiki/Key:addr:county), copied verbatim. |
| `addr:province` | `VARCHAR` | Value of the OSM tag [`addr:province`](https://wiki.openstreetmap.org/wiki/Key:addr:province), copied verbatim. |
| `addr:state` | `VARCHAR` | Value of the OSM tag [`addr:state`](https://wiki.openstreetmap.org/wiki/Key:addr:state), copied verbatim. |
| `addr:country` | `VARCHAR` | Value of the OSM tag [`addr:country`](https://wiki.openstreetmap.org/wiki/Key:addr:country), copied verbatim. |
| `addr:full` | `VARCHAR` | Value of the OSM tag [`addr:full`](https://wiki.openstreetmap.org/wiki/Key:addr:full), copied verbatim. |
| `version` | `UINTEGER` | Version number of the OSM element in this snapshot; it goes up by one with each edit. |
| `timestamp` | `TIMESTAMP WITH TIME ZONE` | UTC time of the last edit to the OSM element in this snapshot. |
| `bbox` | `STRUCT(xmin FLOAT, ymin FLOAT, xmax FLOAT, ymax FLOAT)` | Bounding box of `geometry` as float32 xmin, ymin, xmax, ymax. Layercake writes it so a reader can skip row groups with a bbox filter before it decodes any geometry. |
| `geometry` | `GEOMETRY('OGC:CRS84')` | Point in OGC:CRS84, WKB. For an address on a building or other area, Layercake keeps `ST_PointOnSurface` of the area, not its outline. Can be NULL when geometry construction failed. |

## Overview map and styles

Layercake publishes no tiles, and planet-scale tiles of the full features are out of scope here. The
collection's `overview.pmtiles` is a derived density grid instead: 187,177,764 features counted into square
cells, 2.0° / 0.5° / 0.125° / 0.03125° for zoom bands
0–2, 3–4, 5–6, 7–8
(3,527, 24,831, 150,930, 824,137 cells). It is rebuilt with each upstream rebuild by
`tools/overview.py`. Above zoom 8 the browser overzooms the finest cells; to see features, query the
GeoParquet.

| Style | Shows | How to read it |
|---|---|---|
| `styles/density.json` | Addresses per square kilometre (default) | Features per km² in each grid cell, in 6 classes cut near the 20th, 40th, 60th, 80th and 95th percentiles of the coarsest (2°) grid, so cells read darker as you zoom in to the finer grids. A feature counts in the cell that holds the centre of its bounding box. Density reflects mapping effort as much as the world: see the known limitations. |
| `styles/edit-recency.json` | Mean year of last edit | The mean `timestamp` of the cell's features, as a year: red where the features were last touched before 2012, blue where they were edited since 2024. Old does not mean wrong, but it marks where nobody has checked the map in a long time. |
| `styles/share.json` | Share of addresses with a postcode | The fraction of the cell's addresses that carry `addr:postcode`. A completeness reading: where mappers import addresses from an official register the postcode usually comes with them, and where they map by hand it often does not. |

## Known limitations

- OpenStreetMap is mapped by volunteers. Coverage and detail vary by place and by mapper, and Layercake
  applies no quality checks; the density map shows mapping effort as much as what is on the ground.
- Tag values are free text. Expect synonyms, typos and [skunked tags](https://wiki.openstreetmap.org/wiki/Skunked_tag).
- 147 rows have no geometry (Layercake v0.4.0 keeps an element whose geometry failed to build) and are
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

- Source: [Layercake Addresses page](https://layercake.openstreetmap.us/layers/addresses/), file
  `https://data.openstreetmap.us/layercake/addresses.parquet`, built by [osmus/layercake](https://github.com/osmus/layercake) from the OSM planet file.
- This catalog reads the file in place. `tools/measure.py` computes the sha256 from the full bytes and reads
  the row count, schema, bounding box and the `timestamp` range from the Parquet footer and row-group
  statistics. `tools/overview.py` builds the density grid. Nothing in the file is changed or copied.
- Maintainer: Portolan Mirrors, nissim@radiant.earth. Issues: [https://github.com/portolan-mirrors/osm-layercake/issues](https://github.com/portolan-mirrors/osm-layercake/issues).
