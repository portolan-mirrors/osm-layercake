# Agent guide: addresses

Read the [catalog agent guide](../AGENTS.md) first for keys, coordinates and the moving snapshot.

## What a row is

An OSM node or area with `addr:housenumber` or `addr:housename`. Every geometry is a point: Layercake
replaces an area by `ST_PointOnSurface` of it, so the building outline is not here. To get the outline,
join to [buildings](../buildings/AGENTS.md) on `(type, id)`.

How an address is mapped depends on the country. Where addresses were imported from a national register,
they are often separate nodes, not tags on the building. In central Amsterdam few address rows share an
element with a building outline:

```sql
SELECT count(*) AS addresses, count(b.id) AS on_a_building_outline
FROM read_parquet('https://data.openstreetmap.us/layercake/addresses.parquet') a
LEFT JOIN (SELECT type, id FROM read_parquet('https://data.openstreetmap.us/layercake/buildings.parquet')
           WHERE bbox.xmin BETWEEN 4.87 AND 4.92 AND bbox.ymin BETWEEN 52.35 AND 52.39) b
  ON a.type = b.type AND a.id = b.id
WHERE a.bbox.xmin BETWEEN 4.88 AND 4.91 AND a.bbox.ymin BETWEEN 52.36 AND 52.38;
```

For those, match an address to a building with a point-in-polygon join instead.

## Columns that need care

- The `addr:*` columns are the tag values as entered. `addr:street` and `addr:place` are alternatives:
  an address on a named place with no street has `addr:place` ([Key:addr:place](https://wiki.openstreetmap.org/wiki/Key:addr:place)).
- `addr:conscriptionnumber`, `addr:streetnumber` and `addr:provisionalnumber` are the Czech and Slovak
  numbering systems; `addr:block_number` and `addr:block` are block-based addressing, as in Japan
  (comments in [`sql/addresses.sql`](https://github.com/osmus/layercake/blob/main/sql/addresses.sql)).
- `addr:full` is a free-text address. The upstream SQL calls it "not machine-readable".
- `addr:housenumber` is text: `12a`, `3-5` and `12;14` all occur. Do not cast it to an integer.
- Postcodes are missing on many rows; the `share` style of the overview maps where.

## Recipe: addresses on one street

```sql
SELECT "addr:housenumber" AS number, "addr:postcode" AS postcode
FROM read_parquet('https://data.openstreetmap.us/layercake/addresses.parquet')
WHERE bbox.xmin BETWEEN 4.88 AND 4.91 AND bbox.ymin BETWEEN 52.36 AND 52.38
  AND "addr:street" = 'Prinsengracht'
ORDER BY TRY_CAST(regexp_extract("addr:housenumber", '^[0-9]+') AS INTEGER) LIMIT 10;
```
