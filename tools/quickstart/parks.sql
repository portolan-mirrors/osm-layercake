-- The largest parks and protected areas around Vancouver, by area
INSTALL spatial; LOAD spatial; SET geometry_always_xy = true;
SELECT name[1] AS name, coalesce(boundary, leisure) AS kind,
       round(ST_Area_Spheroid(geometry) / 1e6, 1) AS km2
FROM read_parquet('https://data.openstreetmap.us/layercake/parks.parquet')
WHERE bbox.xmin BETWEEN -123.3 AND -122.9 AND bbox.ymin BETWEEN 49.2 AND 49.4
  AND ST_GeometryType(geometry) IN ('POLYGON', 'MULTIPOLYGON')
ORDER BY km2 DESC LIMIT 5;
