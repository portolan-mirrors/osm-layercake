# Agent guide: waterways

Read the [catalog agent guide](../AGENTS.md) first for keys, coordinates and the moving snapshot.

## What a row is

An OSM way whose `waterway` is `river`, `stream`, `canal`, `ditch`, `drain`, `flowline`, `fairway`
or `link`. Every geometry is a line drawn in the direction of flow, by OSM convention
([Key:waterway](https://wiki.openstreetmap.org/wiki/Key:waterway)). River areas (`water=river`
polygons) are not in this layer, and a river is many ways, split wherever a tag changes.

## Columns that need care

- **`lock_1` and `lock_2` are mislabelled duplicates.** `sql/waterways.sql` names three expressions
  `lock`: the tags `lock`, `lock_name` and `lock_ref`. DuckDB keeps the first as `lock` and renames the
  others, so `lock_1` holds `lock_name` and `lock_2` holds `lock_ref`. If Layercake fixes the alias the
  column names will change.
- `width` and `depth` are text, metres by OSM convention.
- `intermittent` and `seasonal` mark streams that run dry; `seasonal` is a list of seasons.
- `motorboat`, `ship`, `sailboat`, `boat` and `canoe` are access tags (`yes`, `no`, `private`, ...).

## Recipe: locks on a canal network

```sql
SELECT name[1] AS waterway, lock_1 AS lock_name, lock_2 AS lock_ref
FROM read_parquet('https://data.openstreetmap.us/layercake/waterways.parquet')
WHERE lock = 'yes' AND bbox.xmin BETWEEN -3.0 AND -1.5 AND bbox.ymin BETWEEN 52.3 AND 53.0
  AND lock_1 IS NOT NULL
LIMIT 5;
```

## Recipe: length of each waterway type in a basin

```sql
INSTALL spatial; LOAD spatial; SET geometry_always_xy = true;
SELECT waterway, round(sum(ST_Length_Spheroid(geometry)) / 1000) AS km
FROM read_parquet('https://data.openstreetmap.us/layercake/waterways.parquet')
WHERE bbox.xmin BETWEEN 5.8 AND 7.0 AND bbox.ymin BETWEEN 51.7 AND 52.3
GROUP BY 1 ORDER BY 2 DESC;
```

The lengths are of whole ways whose bounding box starts in the box, not the network clipped to it; see
[Read only what you need](../AGENTS.md#read-only-what-you-need) for an exact clip.
