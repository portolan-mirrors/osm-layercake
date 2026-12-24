# Agent guide: boundaries

Read the [catalog agent guide](../AGENTS.md) first for keys, coordinates and the moving snapshot.

## What a row is

An OSM area whose `boundary` is `administrative`, `aboriginal_lands`, `maritime`, `disputed` or
`place`. Most rows are `boundary=administrative`, at every level from countries to city districts.

## Columns that need care

- `admin_level` is **text**, `'2'` to `'12'`, sometimes NULL. Compare it as a string
  (`admin_level = '2'`), and sort it with `TRY_CAST(admin_level AS INTEGER)`. Level 2 is a country; what
  the other levels mean differs by country, per the OSM wiki's
  [admin_level table](https://wiki.openstreetmap.org/wiki/Tag:boundary%3Dadministrative#admin_level).
- `ISO3166-1:alpha2`, `ISO3166-1:alpha3` and `ISO3166-2` carry ISO codes where mappers added them. Unlike
  names, they do not vary by language, so they pick a country or a first-level subdivision without
  guessing at spellings; a boundary that lacks the tag is not found this way. Quote the column names: they
  contain `:` and `-`.
- `name` is a list (values split on `;`). `name[1]` is the first name, often in the local script;
  `names['en']` holds `name:en` as a list.
- `disputed_by`, `claimed_by`, `controlled_by` and `recognized_by` are lists of country codes, from the
  tags of the same names, for disputed territory.
- Polygons are full resolution. A country outline can be megabytes; filter on attributes before you
  read `geometry`.

## Recipe: the subdivision a point is in

```sql
INSTALL spatial; LOAD spatial; SET geometry_always_xy = true;
SELECT admin_level, name[1] AS name
FROM read_parquet('https://data.openstreetmap.us/layercake/boundaries.parquet')
WHERE boundary = 'administrative'
  AND bbox.xmin <= 2.3522 AND bbox.xmax >= 2.3522 AND bbox.ymin <= 48.8566 AND bbox.ymax >= 48.8566
  AND ST_Contains(geometry, ST_Point(2.3522, 48.8566))
ORDER BY TRY_CAST(admin_level AS INTEGER);
```

The bbox test is what makes this fast: it skips every row group whose boxes cannot contain the point.

## Recipe: levels in use in one country

```sql
SELECT admin_level, count(*) AS boundaries
FROM read_parquet('https://data.openstreetmap.us/layercake/boundaries.parquet')
WHERE boundary = 'administrative' AND starts_with("ISO3166-2", 'DE-')
GROUP BY 1 ORDER BY TRY_CAST(admin_level AS INTEGER);
```

Only boundaries that carry an `ISO3166-2` code are counted, which in practice is the first-level
subdivisions; lower levels rarely have the tag.
