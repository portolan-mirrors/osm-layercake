-- Addresses in central Amsterdam, by postcode, from the bbox column alone
SELECT "addr:postcode" AS postcode, count(*) AS addresses
FROM read_parquet('https://data.openstreetmap.us/layercake/addresses.parquet')
WHERE bbox.xmin BETWEEN 4.88 AND 4.91 AND bbox.ymin BETWEEN 52.36 AND 52.38
GROUP BY 1 ORDER BY 2 DESC LIMIT 5;
