-- Reference script: cleaning step as it would run on a Hadoop cluster (local run uses src/pipeline.py)
raw = LOAD '/cinematch/raw/titles.jsonl' USING JsonLoader('key:chararray, id:int, media_type:chararray, title:chararray, language:chararray, year:int, overview:chararray, rating:double, votes:int, popularity:double');
valid = FILTER raw BY title IS NOT NULL AND overview IS NOT NULL AND SIZE(overview) > 20;
uniq = DISTINCT valid;
STORE uniq INTO '/cinematch/clean' USING PigStorage('\t');
