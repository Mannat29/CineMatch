# CineMatch - Big Data Movie & Web Series Recommender

Pipeline: TMDB API -> data/raw (HDFS-style landing) -> PySpark clean + Spark SQL (Hive-style) -> TF-IDF hybrid recommender -> JSON serving store (HBase-style) -> Flask API -> cinematic web UI

## Setup (local laptop)
1. Install Python 3.9-3.12 and Java 11 or 17 (PySpark needs Java).
2. `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and paste your free TMDB v3 API key.

## Run
```
python src/fetch_data.py     # downloads titles (re-run any time: only NEW titles are added)
python src/pipeline.py       # PySpark: clean, analyse, build recommendations
python api/app.py            # API at http://localhost:5000
```
No key yet? `python src/make_sample_data.py` creates fake test data, then run the last two steps.

## API
/api/rows  /api/titles?language=Kannada&type=tv&platform=Netflix&q=name  /api/title/<key>  /api/recommend?keys=a,b  /api/stats

## Tool mapping (for viva)
- HDFS: data/raw landing zone (on a cluster: `hdfs dfs -put data/raw /cinematch/raw`)
- Pig: pig/clean.pig (cleaning/dedupe) - same logic runs in PySpark locally
- Hive: hive/analysis.hql - same queries run through Spark SQL locally
- PySpark: src/pipeline.py (TF-IDF, cosine similarity, hybrid score)
- HBase: hbase/hbase_schema.txt (row key = title key); locally the JSON files act as the serving store
Be honest in the viva: Pig/Hive/HBase are provided as scripts and run through Spark locally.

## Quick start (Windows)
1. Copy `.env.example` to `.env`, paste your TMDB API key (the short v3 key).
2. Double-click `run_all.bat`  (installs, fetches, runs PySpark, opens http://localhost:5000)
3. Later, to just open the app: double-click `start_app.bat`.
The zip ships with SAMPLE data in data/output so the UI opens immediately; run_all.bat replaces it with real TMDB data.

## Troubleshooting
- ReadTimeout from TMDB: change network/hotspot, set DNS to 8.8.8.8, or set PAGES_PER_LANG=2 in .env. Re-running resumes.
- 401 error: wrong key (use API Key, not the long Read Access Token).
- Java error from PySpark: install Java 17 and reopen the terminal.
- UI controls: arrow keys move across posters, Enter opens details, Pick up to 3 titles then open "For You".
