"""Step 2 - PySpark pipeline: clean -> Spark SQL analysis (Hive-style) -> TF-IDF similarity -> hybrid recommendations.
Usage:  python src/pipeline.py
Outputs (data/output): titles.json, recommendations.json, stats.json
"""
import json, os, sys
os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
os.environ.setdefault("PYSPARK_DRIVER_PYTHON", sys.executable)
from pyspark.sql import SparkSession, functions as F, types as T, Window
from pyspark.ml.feature import RegexTokenizer, StopWordsRemover, HashingTF, IDF, Normalizer

RAW, OUT, TOP_N = "data/raw/titles.jsonl", "data/output", 12
spark = (SparkSession.builder.appName("CineMatch").master("local[*]")
         .config("spark.sql.shuffle.partitions", "8").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")

# ---------- 1. Load + clean (same logic as pig/clean.pig) ----------
df = spark.read.json(RAW)
df = (df.dropDuplicates(["key"])
        .filter(F.col("title").isNotNull() & (F.length("overview") > 20))
        .withColumn("rating", F.coalesce(F.col("rating"), F.lit(0.0)).cast("double"))
        .withColumn("votes", F.coalesce(F.col("votes"), F.lit(0)).cast("int")))
df.createOrReplaceTempView("titles")

# ---------- 2. Hive-style analysis with Spark SQL (same queries as hive/analysis.hql) ----------
def rows(q): return [r.asDict() for r in spark.sql(q).collect()]
stats = {
    "by_language": rows("SELECT language, COUNT(*) AS titles, ROUND(AVG(rating),2) AS avg_rating FROM titles GROUP BY language ORDER BY titles DESC"),
    "by_type": rows("SELECT media_type, COUNT(*) AS titles FROM titles GROUP BY media_type"),
    "by_platform": rows("SELECT p AS platform, COUNT(*) AS titles FROM titles LATERAL VIEW explode(platforms) t AS p GROUP BY p ORDER BY titles DESC"),
    "by_genre": rows("SELECT g AS genre, COUNT(*) AS titles FROM titles LATERAL VIEW explode(genres) t AS g GROUP BY g ORDER BY titles DESC"),
    "top_rated": rows("SELECT title, language, rating FROM titles WHERE votes >= 50 ORDER BY rating DESC LIMIT 10"),
}

# ---------- 3. TF-IDF content vectors ----------
text = F.concat_ws(" ",
    F.concat_ws(" ", F.expr("transform(genres, x -> replace(lower(x),' ','_'))")),
    F.concat_ws(" ", F.expr("transform(genres, x -> replace(lower(x),' ','_'))")),   # genres weigh x2
    F.concat_ws(" ", F.expr("transform(cast, x -> replace(lower(x),' ','_'))")),
    F.lower(F.col("language")), F.lower(F.col("overview")))
df = df.withColumn("text", text)
tok = RegexTokenizer(inputCol="text", outputCol="tok", pattern="[^a-z_0-9]+")
rem = StopWordsRemover(inputCol="tok", outputCol="words")
tf = HashingTF(inputCol="words", outputCol="tf", numFeatures=8192)
idf = IDF(inputCol="tf", outputCol="tfidf")
norm = Normalizer(inputCol="tfidf", outputCol="vec", p=2.0)
data = df
for stage in (tok, rem, tf):
    data = stage.transform(data)
data = norm.transform(idf.fit(data).transform(data)).cache()

# ---------- 4. Cosine similarity via an inverted index (vectors are L2-normalised, so dot = cosine) ----------
ex = F.udf(lambda v: list(zip(v.indices.tolist(), v.values.tolist())),
           T.ArrayType(T.StructType([T.StructField("i", T.IntegerType()), T.StructField("w", T.DoubleType())])))
terms = (data.select("key", F.explode(ex("vec")).alias("t"))
             .select("key", F.col("t.i").alias("i"), F.col("t.w").alias("w")).cache())
x, y = terms.alias("x"), terms.alias("y")
sim = (x.join(y, F.col("x.i") == F.col("y.i")).filter(F.col("x.key") != F.col("y.key"))
        .groupBy(F.col("x.key").alias("ka"), F.col("y.key").alias("kb"))
        .agg(F.sum(F.col("x.w") * F.col("y.w")).alias("sim")))
ma = data.select(F.col("key").alias("ka"), F.col("language").alias("la"))
mb = data.select(F.col("key").alias("kb"), "rating", "votes", F.col("language").alias("lb"))
pairs = (sim.join(ma, "ka").join(mb, "kb")
          .withColumn("score",  # hybrid: content similarity + rating + popularity + same-language bonus
              0.75 * F.col("sim") + 0.15 * (F.col("rating") / 10)
              + 0.10 * F.least(F.lit(1.0), F.log10(F.col("votes") + 1) / 4)
              + F.when(F.col("la") == F.col("lb"), 0.05).otherwise(0.0)))
w = Window.partitionBy("ka").orderBy(F.desc("score"))
recs = (pairs.withColumn("rk", F.row_number().over(w)).filter(F.col("rk") <= TOP_N)
        .groupBy("ka").agg(F.collect_list(F.struct("rk", F.col("kb").alias("key"), F.round("score", 4).alias("score"))).alias("r")))
rec_map = {r["ka"]: [x["key"] for x in sorted(r["r"], key=lambda x: x["rk"])] for r in recs.collect()}

# ---------- 5. Write serving files (loaded into HBase in real cluster, see hbase/) ----------
cols = ["key", "id", "media_type", "title", "language", "year", "release_date", "genres", "overview",
        "rating", "votes", "popularity", "cast", "platforms", "subscription", "poster", "backdrop"]
titles = [r.asDict() for r in data.select(*cols).collect()]
os.makedirs(OUT, exist_ok=True)
json.dump(titles, open(f"{OUT}/titles.json", "w", encoding="utf-8"), ensure_ascii=False)
json.dump(rec_map, open(f"{OUT}/recommendations.json", "w"))
json.dump(stats, open(f"{OUT}/stats.json", "w"), ensure_ascii=False)
print(f"Done: {len(titles)} titles, {len(rec_map)} recommendation lists -> {OUT}/")
spark.stop()
