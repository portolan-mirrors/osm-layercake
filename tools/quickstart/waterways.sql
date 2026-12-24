-- Named rivers crossing a box around Basel, by number of OSM ways
SELECT name[1] AS river, count(*) AS segments
FROM read_parquet('https://data.openstreetmap.us/layercake/waterways.parquet')
WHERE waterway = 'river' AND bbox.xmin < 7.65 AND bbox.xmax > 7.55 AND bbox.ymin < 47.6 AND bbox.ymax > 47.52
  AND name IS NOT NULL
GROUP BY 1 ORDER BY 2 DESC LIMIT 5;
