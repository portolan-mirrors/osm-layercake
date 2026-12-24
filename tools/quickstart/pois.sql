-- The most common amenities in central Lisbon
SELECT amenity, count(*) AS places
FROM read_parquet('https://data.openstreetmap.us/layercake/pois.parquet')
WHERE bbox.xmin BETWEEN -9.16 AND -9.12 AND bbox.ymin BETWEEN 38.70 AND 38.73
  AND amenity IS NOT NULL
GROUP BY 1 ORDER BY 2 DESC LIMIT 5;
