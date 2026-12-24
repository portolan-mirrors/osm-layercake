-- Countries (admin_level 2) with their ISO 3166-1 codes
SELECT name[1] AS name, "ISO3166-1:alpha2" AS iso2, "ISO3166-1:alpha3" AS iso3
FROM read_parquet('https://data.openstreetmap.us/layercake/boundaries.parquet')
WHERE boundary = 'administrative' AND admin_level = '2' AND "ISO3166-1:alpha2" IS NOT NULL
ORDER BY iso2 LIMIT 5;
