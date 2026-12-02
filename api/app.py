"""Step 3 - Flask API serving the pipeline output. Usage: python api/app.py  -> http://localhost:5000"""
import json, os
from collections import defaultdict
from flask import Flask, jsonify, request, send_from_directory
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "output")
STATIC = os.path.join(os.path.dirname(__file__), "..", "static")
app = Flask(__name__, static_folder=STATIC, static_url_path="")

def load():
    t = json.load(open(f"{OUT}/titles.json", encoding="utf-8"))
    return {x["key"]: x for x in t}, json.load(open(f"{OUT}/recommendations.json")), json.load(open(f"{OUT}/stats.json", encoding="utf-8"))
TITLES, RECS, STATS = load()

def card(x):  # lightweight version for lists
    return {k: x[k] for k in ("key", "title", "language", "year", "media_type", "rating", "poster", "backdrop", "genres", "platforms", "overview")}

@app.route("/")
def index(): return send_from_directory(STATIC, "index.html")

@app.route("/api/titles")
def titles():
    lang, mt, plat, q = (request.args.get(k) for k in ("language", "type", "platform", "q"))
    out = list(TITLES.values())
    if lang: out = [x for x in out if x["language"] == lang]
    if mt: out = [x for x in out if x["media_type"] == mt]
    if plat: out = [x for x in out if plat in (x["platforms"] or [])]
    if q: out = [x for x in out if q.lower() in x["title"].lower()]
    out.sort(key=lambda x: -(x["popularity"] or 0))
    return jsonify([card(x) for x in out[:int(request.args.get("limit", 60))]])

@app.route("/api/title/<key>")
def detail(key):
    x = TITLES.get(key)
    if not x: return jsonify({"error": "not found"}), 404
    return jsonify({**x, "similar": [card(TITLES[k]) for k in RECS.get(key, []) if k in TITLES]})

@app.route("/api/recommend")  # /api/recommend?keys=movie-1,tv-5  -> blended recommendations for liked titles
def recommend():
    liked = [k for k in request.args.get("keys", "").split(",") if k in TITLES]
    score = defaultdict(float)
    for k in liked:
        for rank, r in enumerate(RECS.get(k, [])):
            if r not in liked: score[r] += 1.0 / (rank + 1)
    top = sorted(score, key=score.get, reverse=True)[:20]
    return jsonify([card(TITLES[k]) for k in top])

@app.route("/api/rows")  # home screen rows
def rows():
    allt = sorted(TITLES.values(), key=lambda x: -(x["popularity"] or 0))
    r = [{"name": "Trending now", "items": [card(x) for x in allt[:15]]},
         {"name": "Top rated web series", "items": [card(x) for x in sorted((x for x in allt if x["media_type"] == "tv"), key=lambda x: -x["rating"])[:15]]}]
    for lang in ("Hindi", "Kannada", "Bengali", "Telugu", "Tamil", "Malayalam", "English"):
        items = [card(x) for x in allt if x["language"] == lang][:15]
        if items: r.append({"name": f"Popular in {lang}", "items": items})
    return jsonify(r)

@app.route("/api/stats")
def stats(): return jsonify(STATS)

if __name__ == "__main__":
    app.run(debug=True, port=5000)
