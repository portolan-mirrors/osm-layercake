# Agent guide: points of interest

Read the [catalog agent guide](../AGENTS.md) first for keys, coordinates and the moving snapshot.

## What a row is

An OSM node or area with at least one of twelve top-level keys: `amenity`, `attraction`, `club`,
`craft`, `education`, `healthcare`, `historic` (not `yes` or `no`), `leisure`, `office`,
`playground`, `shop` or `tourism`. Areas keep their polygon, so a query that wants one point per place
needs `ST_PointOnSurface(geometry)`.

## Columns that need care

- The twelve key columns are not exclusive: a pharmacy can be `amenity=pharmacy` and
  `healthcare=pharmacy`. Filter on the key you mean, and do not add the keys' counts together.
- The same place can be mapped twice, as a node and as the outline of its building; both rows are here.
- `leisure` includes `pitch`, `playground` and `garden`, which are numerous small features.
- `cuisine` is a list, split on `;`. Test membership with `list_contains(cuisine, 'pizza')`.
- `foods`, `drinks` and `diets` are maps of `food:*`, `drink:*` and `diet:*` tags, keyed by the suffix:
  `diets['vegan']` is the value of `diet:vegan`.
- `opening_hours` is the raw OSM syntax
  ([Key:opening_hours](https://wiki.openstreetmap.org/wiki/Key:opening_hours)), not parsed.
- `brand:wikidata` and `operator:wikidata` link chains and operators to Wikidata. A filter on the ID
  avoids spelling variants of the name, but it finds only the outlets that mappers gave the ID: some
  outlets carry `brand` and no `brand:wikidata`. The recipe below adds those by name.

## Recipe: hospitals in a country

The cross-layer query, a point-in-polygon join with [boundaries](../boundaries/AGENTS.md), is in the
[catalog agent guide](../AGENTS.md#advanced-recipe-hospitals-in-one-country).

## Recipe: one brand's outlets, by Wikidata id and by name

```sql
SELECT "brand:wikidata" IS NOT NULL AS has_wikidata_id, count(*) AS outlets
FROM read_parquet('https://data.openstreetmap.us/layercake/pois.parquet')
WHERE ("brand:wikidata" = 'Q151954' OR ("brand:wikidata" IS NULL AND lower(brand) = 'lidl'))
  AND bbox.xmin BETWEEN -5.5 AND 10.0 AND bbox.ymin BETWEEN 41.0 AND 51.5
GROUP BY 1 ORDER BY 2 DESC;
```

Mappers tag Lidl with `brand:wikidata=Q151954`. The query counts its outlets in a box around France, which
also takes in parts of the neighbouring countries: those with the ID, and those tagged `brand=Lidl` (any
case) without one. An outlet with neither tag is still missed, and so is one with no ID whose `brand` is
spelt differently.

## Recipe: vegan options in one city

```sql
SELECT amenity, count(*) AS places
FROM read_parquet('https://data.openstreetmap.us/layercake/pois.parquet')
WHERE bbox.xmin BETWEEN 13.30 AND 13.50 AND bbox.ymin BETWEEN 52.45 AND 52.57
  AND diets['vegan'] IN ('yes', 'only')
GROUP BY 1 ORDER BY 2 DESC LIMIT 5;
```
