# Agent guide: settlements

Read the [catalog agent guide](../AGENTS.md) first for keys, coordinates and the moving snapshot.

## What a row is

A named OSM **node** with a `place` tag from `city` down to `city_block` (the full list is in the
README). Every row is a point; place areas without a node, and unnamed place nodes, are not in the layer.
<!-- SELECT type FROM read_parquet('https://data.openstreetmap.us/layercake/settlements.parquet') WHERE type <> 'node' LIMIT 1 -->

## Columns that need care

- `place` is the mapper's judgement of the settlement's size or role
  ([Key:place](https://wiki.openstreetmap.org/wiki/Key:place)); it is not an administrative status.
- `population` is the `population` tag cast to an unsigned integer. A value that is not a plain integer
  (`ca. 5000`, `5,000`) becomes NULL, and the tag has no date: figures from different censuses sit side
  by side.
- Unlike the other layers, `name`, `alt_name` and `official_name` are plain strings here, and the
  `names`-style maps hold single strings, not lists: the upstream SQL does not split them on `;`.
- `wikidata` is the best key for joining to other gazetteers.

## Recipe: the largest towns in a country

Settlements carry no country column. Take the country polygon from
[boundaries](../boundaries/AGENTS.md):

```sql
INSTALL spatial; LOAD spatial; SET geometry_always_xy = true;
SET VARIABLE gh = (
  SELECT geometry FROM read_parquet('https://data.openstreetmap.us/layercake/boundaries.parquet')
  WHERE boundary = 'administrative' AND admin_level = '2' AND "ISO3166-1:alpha2" = 'GH');
SELECT name, place, population
FROM read_parquet('https://data.openstreetmap.us/layercake/settlements.parquet')
WHERE place IN ('city', 'town') AND population IS NOT NULL
  AND bbox.xmin BETWEEN ST_XMin(getvariable('gh')) AND ST_XMax(getvariable('gh'))
  AND bbox.ymin BETWEEN ST_YMin(getvariable('gh')) AND ST_YMax(getvariable('gh'))
  AND ST_Intersects(geometry, getvariable('gh'))
ORDER BY population DESC LIMIT 5;
```
