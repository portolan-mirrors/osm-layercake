# Agent guide: parks

Read the [catalog agent guide](../AGENTS.md) first for keys, coordinates and the moving snapshot.

## What a row is

An OSM node or area tagged `boundary=national_park`, `boundary=protected_area`, `leisure=park` or
`leisure=nature_reserve`. `leisure=park` is the most common by count.
<!-- SELECT k FROM (SELECT coalesce(boundary, leisure) AS k, count(*) AS n FROM read_parquet('https://data.openstreetmap.us/layercake/parks.parquet') GROUP BY 1 ORDER BY 2 DESC LIMIT 1) WHERE k <> 'park' -->
A park mapped
only as a node has a point geometry and no area.

## Columns that need care

- A row can carry both `boundary` and `leisure`. Pick one with `coalesce(boundary, leisure)`.
- `boundary=national_park` is not limited to legally designated national parks. Mappers use it for
  large parks of several kinds; around Vancouver it is on regional and provincial parks. Use
  `protect_class` and `protection_title` for the designation.
- `protect_class` is a code from the OSM protection scheme (1a to 6 follow the IUCN categories, higher
  numbers are other kinds of protection); the values are defined on
  [Key:protect_class](https://wiki.openstreetmap.org/wiki/Key:protect_class). `iucn_level` is a
  separate, older tag for the IUCN category.
- `start_date` is text in any of the forms the OSM wiki allows (`1872`, `1872-03-01`, `~1900`).

## Recipe: protection classes in a region

```sql
SELECT protect_class, count(*) AS areas
FROM read_parquet('https://data.openstreetmap.us/layercake/parks.parquet')
WHERE bbox.xmin BETWEEN 5.9 AND 10.5 AND bbox.ymin BETWEEN 45.8 AND 47.8
  AND protect_class IS NOT NULL
GROUP BY 1 ORDER BY 2 DESC LIMIT 6;
```

## Recipe: green space per settlement

Join to [settlements](../settlements/AGENTS.md) by distance: the total area of the parks whose centroid
lies within about 2 km of each town node. Whole parks count, so a large park whose centroid is farther
away is missed, and one whose centroid is near counts in full.

```sql
INSTALL spatial; LOAD spatial; SET geometry_always_xy = true;
WITH towns AS (
  SELECT id, name, geometry FROM read_parquet('https://data.openstreetmap.us/layercake/settlements.parquet')
  WHERE place = 'town' AND bbox.xmin BETWEEN 4.0 AND 5.0 AND bbox.ymin BETWEEN 51.5 AND 52.2),
parks AS (
  SELECT geometry FROM read_parquet('https://data.openstreetmap.us/layercake/parks.parquet')
  WHERE leisure = 'park' AND bbox.xmax >= 3.9 AND bbox.xmin <= 5.1 AND bbox.ymax >= 51.4 AND bbox.ymin <= 52.3
    AND ST_GeometryType(geometry) IN ('POLYGON', 'MULTIPOLYGON'))
SELECT t.name, t.id, round(sum(ST_Area_Spheroid(p.geometry)) / 1e4, 1) AS park_hectares
FROM towns t JOIN parks p ON ST_DWithin(t.geometry, ST_Centroid(p.geometry), 0.02)
GROUP BY t.id, t.name ORDER BY park_hectares DESC LIMIT 5;
```

`ST_DWithin` here takes degrees (0.02° is about 2 km of latitude); it is a neighbourhood filter, not an
exact distance.
