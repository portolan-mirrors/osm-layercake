-- The most populous cities, by the population tag
SELECT name, population, wikidata
FROM read_parquet('https://data.openstreetmap.us/layercake/settlements.parquet')
WHERE place = 'city' AND population IS NOT NULL
ORDER BY population DESC LIMIT 5;
