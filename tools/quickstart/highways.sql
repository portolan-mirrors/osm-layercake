-- Kilometres of each road class: whole ways whose bbox starts in central Lyon
INSTALL spatial; LOAD spatial; SET geometry_always_xy = true;
SELECT highway, round(sum(ST_Length_Spheroid(geometry)) / 1000, 1) AS km
FROM read_parquet('https://data.openstreetmap.us/layercake/highways.parquet')
WHERE bbox.xmin BETWEEN 4.82 AND 4.86 AND bbox.ymin BETWEEN 45.74 AND 45.77
  AND ST_GeometryType(geometry) IN ('LINESTRING', 'MULTILINESTRING')
GROUP BY 1 ORDER BY 2 DESC LIMIT 5;
