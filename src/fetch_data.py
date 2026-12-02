"""Step 1 - Ingestion. Pulls movies + web series from TMDB into data/raw/titles.jsonl.
Incremental: titles already saved are skipped, so re-running only adds NEW titles.
Usage:  python src/fetch_data.py
"""
import os, json, time, datetime, requests
from dotenv import load_dotenv
load_dotenv()
KEY = os.getenv("TMDB_API_KEY")
PAGES = int(os.getenv("PAGES_PER_LANG", "5"))
BASE = "https://api.themoviedb.org/3"
LANGS = {"hi": "Hindi", "en": "English", "bn": "Bengali", "kn": "Kannada",
         "te": "Telugu", "ta": "Tamil", "ml": "Malayalam"}
OUT = os.path.join("data", "raw", "titles.jsonl")
IMG = "https://image.tmdb.org/t/p/"

SESSION = requests.Session()

def get(path, **p):
    """GET with retries. Returns None if TMDB stays unreachable (caller skips that item)."""
    p["api_key"] = KEY
    for attempt in range(6):
        try:
            r = SESSION.get(BASE + path, params=p, timeout=(10, 45))
            if r.status_code == 429:
                time.sleep(3); continue
            if r.status_code >= 500:
                time.sleep(2 * (attempt + 1)); continue
            r.raise_for_status()
            return r.json()
        except (requests.Timeout, requests.ConnectionError):
            print("  slow network, retrying...", attempt + 1)
            time.sleep(2 * (attempt + 1))
    return None

def existing_keys():
    if not os.path.exists(OUT): return set()
    with open(OUT, encoding="utf-8") as f:
        return {json.loads(l)["key"] for l in f if l.strip()}

def build(mt, d, lang):
    prov = d.get("watch/providers", {}).get("results", {}).get("IN", {})
    platforms = sorted({x["provider_name"] for k in ("flatrate", "rent", "buy") for x in prov.get(k, [])})
    subs = sorted({x["provider_name"] for x in prov.get("flatrate", [])})
    date = d.get("release_date") or d.get("first_air_date") or ""
    cast = [c["name"] for c in d.get("credits", {}).get("cast", [])[:6]]
    return {
        "key": f"{mt}-{d['id']}", "id": d["id"], "media_type": mt,
        "title": d.get("title") or d.get("name"), "language": LANGS[lang],
        "year": int(date[:4]) if date[:4].isdigit() else None, "release_date": date,
        "genres": [g["name"] for g in d.get("genres", [])],
        "overview": d.get("overview", ""), "rating": d.get("vote_average", 0),
        "votes": d.get("vote_count", 0), "popularity": d.get("popularity", 0),
        "cast": cast, "platforms": platforms, "subscription": subs,
        "poster": IMG + "w500" + d["poster_path"] if d.get("poster_path") else None,
        "backdrop": IMG + "w1280" + d["backdrop_path"] if d.get("backdrop_path") else None,
    }

def main():
    if not KEY: raise SystemExit("Set TMDB_API_KEY in .env first")
    seen = existing_keys(); added = 0
    today = datetime.date.today().isoformat()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "a", encoding="utf-8") as out:
        for lang, lname in LANGS.items():
            for mt, datef in (("movie", "primary_release_date"), ("tv", "first_air_date")):
                # two passes: most popular + most recent (so brand-new titles are included)
                for sort in ("popularity.desc", datef + ".desc"):
                    for page in range(1, PAGES + 1):
                        q = {"with_original_language": lang, "sort_by": sort, "page": page,
                             "vote_count.gte": 5, datef + ".lte": today}
                        for item in (get(f"/discover/{mt}", **q) or {}).get("results", []):
                            key = f"{mt}-{item['id']}"
                            if key in seen or not item.get("overview"): continue
                            d = get(f"/{mt}/{item['id']}", append_to_response="credits,watch/providers")
                            if not d: continue   # skip; it will be picked up on the next run
                            out.write(json.dumps(build(mt, d, lang), ensure_ascii=False) + "\n")
                            out.flush(); seen.add(key); added += 1
                print(f"{lname:10} {mt:5} done, new titles so far: {added}")
    print("Added", added, "new titles ->", OUT)

if __name__ == "__main__":
    main()
