-- Wetland types in the Okavango Delta
SELECT coalesce(wetland, 'not specified') AS wetland, count(*) AS features
FROM read_parquet('https://data.openstreetmap.us/layercake/wetlands.parquet')
WHERE bbox.xmin BETWEEN 22.0 AND 24.0 AND bbox.ymin BETWEEN -20.0 AND -18.5
GROUP BY 1 ORDER BY 2 DESC LIMIT 5;
