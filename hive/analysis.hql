-- Reference Hive queries (the same queries run through Spark SQL in src/pipeline.py)
CREATE EXTERNAL TABLE IF NOT EXISTS titles (key STRING, id INT, media_type STRING, title STRING, language STRING, year INT,
  genres ARRAY<STRING>, overview STRING, rating DOUBLE, votes INT, popularity DOUBLE, platforms ARRAY<STRING>)
ROW FORMAT SERDE 'org.apache.hive.hcatalog.data.JsonSerDe' LOCATION '/cinematch/clean';
SELECT language, COUNT(*) AS titles, ROUND(AVG(rating),2) FROM titles GROUP BY language ORDER BY titles DESC;
SELECT p, COUNT(*) FROM titles LATERAL VIEW explode(platforms) t AS p GROUP BY p;
SELECT g, COUNT(*) FROM titles LATERAL VIEW explode(genres) t AS g GROUP BY g;
SELECT title, language, rating FROM titles WHERE votes >= 50 ORDER BY rating DESC LIMIT 10;
