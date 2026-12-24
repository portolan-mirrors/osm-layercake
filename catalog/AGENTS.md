# Agent guide: OpenStreetMap Layercake

Every claim here is quoted from a source or measured from the data, and every SQL block and claim
check runs in `tests/test_queries.py` against the published files. Row counts, sizes and dates are
not repeated here: read `table:row_count`, `file:size` and `updated` from each `collection.json`,
because they change when the files are rebuilt.

## What you are querying

Nine collections, one per Layercake layer. Each has one GeoParquet file at
`https://data.openstreetmap.us/layercake/<layer>.parquet`, hosted by OpenStreetMap US, not by this
catalog. The collection's `data` asset links it. This catalog hosts only metadata, an item mirror
(`items.parquet`), a density overview (`overview.pmtiles`), styles and these guides.

| Collection | Geometry |
|---|---|
| [addresses](addresses/AGENTS.md) | points (areas reduced to a point on the surface) |
| [boundaries](boundaries/AGENTS.md) | polygons |
| [buildings](buildings/AGENTS.md) | polygons |
| [highways](highways/AGENTS.md) | mostly lines, plus nodes and areas |
| [parks](parks/AGENTS.md) | polygons and some points |
| [pois](pois/AGENTS.md) | points and polygons |
| [settlements](settlements/AGENTS.md) | points |
| [waterways](waterways/AGENTS.md) | lines |
| [wetlands](wetlands/AGENTS.md) | polygons and some points |

## The data moves

OpenStreetMap US overwrites each file at the same URL when it rebuilds Layercake from a newer planet
file, and keeps no earlier build. Two consequences:

- The same query can return different rows next week. Record `layercake:etag` and `file:checksum`
  from the collection with any result you need to reproduce, or download the file.
- `file:size`, `file:checksum` and `table:row_count` describe the file as this catalog last measured it.
  The sync re-measures a rebuilt file on its next successful daily run. Compare `layercake:source_updated` (the file's
  Last-Modified when measured) with a fresh `HEAD` if it matters.

## Keys and joins

- **`(type, id)` is the key.** `id` is the OSM element id and is unique only within an element type: a
  node and a way can share an id. Join and deduplicate on both columns.
  <!-- SELECT type, id FROM read_parquet('https://data.openstreetmap.us/layercake/settlements.parquet') GROUP BY ALL HAVING count(*) > 1 LIMIT 1 -->
- **One element can be in several layers.** A building tagged `amenity=hospital` and `addr:housenumber` is a row in
  `buildings`, `pois` and `addresses`, with the same `type` and `id`. Join on `(type, id)` to combine
  them; do not add their counts up as distinct places. Only `addr:housenumber` or `addr:housename`
  qualifies an element for `addresses`; `addr:street` or `addr:postcode` alone does not.
- There are no foreign keys between layers. Spatial joins (point in boundary polygon) are the usual way
  to combine them.

## Coordinates

Geometry is WKB in OGC:CRS84, longitude then latitude, in degrees. DuckDB 2.0 asks you to say so: run
`SET geometry_always_xy = true;` before any spatial function, or `ST_Area_Spheroid` and
`ST_Length_Spheroid` stop with an axis-order error. Use those spheroid functions (metres) for areas and
lengths; planar `ST_Area` on degrees is meaningless.

## Read only what you need

Each file is one planet-wide Parquet file sorted on a Hilbert curve (`postprocess.sh` in the Layercake
repository), with a `bbox` struct column. A filter on `bbox.xmin` and `bbox.ymin` lets DuckDB skip
row groups, so a city query reads a few megabytes even from the buildings file. Without a bbox filter a
query reads the columns it names from every row group. Name columns; avoid `SELECT *`.

The recipes filter with `bbox.xmin BETWEEN w AND e AND bbox.ymin BETWEEN s AND n`. That keeps features
whose bounding box has its south-west corner in the box: a cheap neighbourhood selection. It misses a
feature that enters the box from the west or south, and keeps all of one that runs out to the east or
north, so a sum of lengths or areas is a total over whole selected features, not over the box. For an
exact total inside an area, prune with an overlap test (`bbox.xmax >= w AND bbox.xmin <= e AND
bbox.ymax >= s AND bbox.ymin <= n`) and measure `ST_Intersection(geometry, area)`.

## Advanced recipe: hospitals in one country

Points of interest within a country polygon from the boundaries layer. The bbox filter skips the row
groups outside Kenya's extent; `ST_Intersects` then tests the polygons. This is the query in the
catalog's portolan-data issue.

```sql
INSTALL spatial; LOAD spatial; SET geometry_always_xy = true;
SET VARIABLE ke = (
  SELECT geometry FROM read_parquet('https://data.openstreetmap.us/layercake/boundaries.parquet')
  WHERE boundary = 'administrative' AND admin_level = '2' AND "ISO3166-1:alpha2" = 'KE');
SELECT count(*) AS hospitals
FROM read_parquet('https://data.openstreetmap.us/layercake/pois.parquet')
WHERE amenity = 'hospital'
  AND bbox.xmax >= ST_XMin(getvariable('ke')) AND bbox.xmin <= ST_XMax(getvariable('ke'))
  AND bbox.ymax >= ST_YMin(getvariable('ke')) AND bbox.ymin <= ST_YMax(getvariable('ke'))
  AND ST_Intersects(geometry, getvariable('ke'));
```

It returns one row. The count moves with each rebuild, so it is not quoted here. It counts OSM features tagged `amenity=hospital`, as points or outlines; the same hospital mapped as both a
node and a building outline counts twice, and clinics tagged `amenity=clinic` are not included.

## Finding things

- `items.parquet` in each collection is a one-row stac-geoparquet mirror of its item, for clients that
  search items.
- Tag meanings live on the OSM wiki. Each `table:columns` description links the key's wiki page.
- The upstream SQL that builds each layer is linked from each collection as the `source-sql` asset.

## License

ODbL 1.0. Anything you publish from these files must credit "© OpenStreetMap contributors"; an adapted
database you use publicly must be offered under the ODbL. The [catalog README](README.md#license) covers
produced works such as maps and charts.
