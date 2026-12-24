-- Building types in central Nairobi
SELECT building, count(*) AS buildings
FROM read_parquet('https://data.openstreetmap.us/layercake/buildings.parquet')
WHERE bbox.xmin BETWEEN 36.80 AND 36.84 AND bbox.ymin BETWEEN -1.30 AND -1.27
GROUP BY 1 ORDER BY 2 DESC LIMIT 5;
