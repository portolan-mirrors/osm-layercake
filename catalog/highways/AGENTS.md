# Agent guide: highways

Read the [catalog agent guide](../AGENTS.md) first for keys, coordinates and the moving snapshot.

## What a row is

An OSM element with a `highway` tag, in three shapes:

- **Lines**: ways that are not `area=yes`. These are the road and path network.
- **Points**: nodes such as `highway=crossing`, `traffic_signals`, `bus_stop` and `street_lamp`.
- **Polygons**: `area=yes` ways and multipolygon relations, such as pedestrian squares.

Filter on the geometry type before you measure lengths, or points and squares will be mixed in.

## Columns that need care

- `highway` is the class ([Key:highway](https://wiki.openstreetmap.org/wiki/Key:highway)). `footway`,
  `path`, `cycleway` and `steps` are not roads for cars.
- `maxspeed`, `lanes`, `width` and `layer` are text. `maxspeed` carries units in some countries
  (`20 mph`) and none in others (km/h is implied).
- `oneway` is mostly `yes`, `no` or `-1`; `-1` means one way against the direction the line is drawn ([Key:oneway](https://wiki.openstreetmap.org/wiki/Key:oneway)).
- A road is split into many ways wherever a tag changes, so a count of rows is not a count of roads.
- Layercake added `oneway:bicycle` and `cycleway:both` to this layer on its main branch on 2026-12-16
  ([613790e](https://github.com/osmus/layercake/commit/613790e2de2cfd071511cd91655f5b103681c9a6)), after
  release v0.4.1. Whether the current file has them depends on which build it is; `table:columns` in the
  collection lists the columns of the file as last measured.

## Recipe: speed limits in central London

```sql
SELECT maxspeed, count(*) AS ways
FROM read_parquet('https://data.openstreetmap.us/layercake/highways.parquet')
WHERE bbox.xmin BETWEEN -0.15 AND -0.10 AND bbox.ymin BETWEEN 51.49 AND 51.52
  AND maxspeed IS NOT NULL
GROUP BY 1 ORDER BY 2 DESC LIMIT 5;
```

## Recipe: the length of the cycle network in Copenhagen

```sql
INSTALL spatial; LOAD spatial; SET geometry_always_xy = true;
SELECT round(sum(ST_Length_Spheroid(geometry)) / 1000) AS km
FROM read_parquet('https://data.openstreetmap.us/layercake/highways.parquet')
WHERE bbox.xmin BETWEEN 12.50 AND 12.65 AND bbox.ymin BETWEEN 55.62 AND 55.72
  AND (highway = 'cycleway' OR cycleway IN ('track', 'lane'))
  AND ST_GeometryType(geometry) IN ('LINESTRING', 'MULTILINESTRING');
```

The total is over whole ways whose bounding box starts in the box, not the network clipped to it; see
[Read only what you need](../AGENTS.md#read-only-what-you-need) for an exact clip.
