# Agent guide: wetlands

Read the [catalog agent guide](../AGENTS.md) first for keys, coordinates and the moving snapshot.

## What a row is

An OSM node or area tagged `natural=wetland`. Most are polygons; a wetland mapped as a node has no area.

## Columns that need care

- `wetland` is the type ([Key:wetland](https://wiki.openstreetmap.org/wiki/Key:wetland)): `bog`,
  `swamp`, `marsh`, `mangrove` and so on. Many rows have no `wetland` tag at all; treat NULL as
  "type not recorded", not as a type.
- `salt`, `tidal` and `intermittent` are `yes`/`no` tags; `seasonal` and `crop` are lists.
- `source` names where the mapper took the outline from, as free text.

## Recipe: mangrove area in a delta

```sql
INSTALL spatial; LOAD spatial; SET geometry_always_xy = true;
SELECT round(sum(ST_Area_Spheroid(geometry)) / 1e6) AS mangrove_km2
FROM read_parquet('https://data.openstreetmap.us/layercake/wetlands.parquet')
WHERE wetland = 'mangrove'
  AND bbox.xmin BETWEEN 88.0 AND 90.0 AND bbox.ymin BETWEEN 21.5 AND 22.5
  AND ST_GeometryType(geometry) IN ('POLYGON', 'MULTIPOLYGON');
```

This sums whole mapped polygons whose bounding box starts in a box around the Sundarbans. Overlapping polygons count twice, so treat it
as a check on mapping coverage, not as a land-cover statistic.
