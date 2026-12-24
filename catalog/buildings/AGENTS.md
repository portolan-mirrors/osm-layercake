# Agent guide: buildings

Read the [catalog agent guide](../AGENTS.md) first for keys, coordinates and the moving snapshot.

## What a row is

An OSM area with a `building` tag of any value. This is the largest Layercake file, so always filter on
`bbox` first: a city-sized query then reads a few row groups instead of the whole file.

## Columns that need care

- `building` is `yes` for most footprints, which means "a building, type not recorded". Only the other
  values say what the building is. The `share` overview style maps where types are recorded.
- `height`, `roof:height`, `building:levels` and `roof:levels` are text, as mapped. Heights are metres
  by OSM convention ([Key:height](https://wiki.openstreetmap.org/wiki/Key:height)), but units such as
  `ft` or `'` also occur. Use `TRY_CAST` and expect NULLs.
- Addresses are not in this layer. Since Layercake v0.3.0 the `addr:*` tags are in
  [addresses](../addresses/AGENTS.md); join on `(type, id)`.
- `building:part` is here only when the element also has `building`. Parts mapped on their own (3D
  building parts) are not in the layer.

## Recipe: building heights in lower Manhattan

```sql
SELECT TRY_CAST(height AS DOUBLE) AS height_m, count(*) AS buildings
FROM read_parquet('https://data.openstreetmap.us/layercake/buildings.parquet')
WHERE bbox.xmin BETWEEN -74.02 AND -73.97 AND bbox.ymin BETWEEN 40.70 AND 40.76
  AND TRY_CAST(height AS DOUBLE) > 150
GROUP BY 1 ORDER BY 1 DESC LIMIT 5;
```

## Recipe: footprint area by building type

```sql
INSTALL spatial; LOAD spatial; SET geometry_always_xy = true;
SELECT building, count(*) AS n, round(sum(ST_Area_Spheroid(geometry)) / 1e4, 1) AS hectares
FROM read_parquet('https://data.openstreetmap.us/layercake/buildings.parquet')
WHERE bbox.xmin BETWEEN 36.80 AND 36.84 AND bbox.ymin BETWEEN -1.30 AND -1.27
GROUP BY 1 ORDER BY 3 DESC LIMIT 5;
```
