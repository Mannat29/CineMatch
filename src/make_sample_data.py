"""Creates a small FAKE dataset with the same structure as TMDB output (for testing without a key)."""
import json, random, os
random.seed(7)
LANGS = ["Hindi", "English", "Bengali", "Kannada", "Telugu", "Tamil", "Malayalam"]
GEN = ["Action", "Drama", "Comedy", "Thriller", "Romance", "Crime", "Sci-Fi", "Family"]
PLAT = ["Netflix", "Amazon Prime Video", "JioHotstar", "ZEE5", "Sony LIV"]
CAST = ["Asha Rao", "Vikram Das", "Meera Nair", "Rohan Sen", "Kavya Gowda", "Arjun Reddy", "Nila Iyer", "Imran Khan"]
rows = []
for i in range(1, 91):
    g = random.sample(GEN, 2); lang = random.choice(LANGS); mt = random.choice(["movie", "tv"])
    rows.append({"key": f"{mt}-{i}", "id": i, "media_type": mt, "title": f"Sample {g[0]} {i}",
        "language": lang, "year": random.randint(2015, 2026), "release_date": "2024-01-01", "genres": g,
        "overview": f"A {g[0].lower()} {g[1].lower()} story set in a {lang} speaking town about family, revenge and love.",
        "rating": round(random.uniform(5, 9), 1), "votes": random.randint(10, 5000),
        "popularity": random.uniform(1, 100), "cast": random.sample(CAST, 3),
        "platforms": random.sample(PLAT, 2), "subscription": [random.choice(PLAT)],
        "poster": None, "backdrop": None})
os.makedirs("data/raw", exist_ok=True)
with open("data/raw/titles.jsonl", "w", encoding="utf-8") as f:
    for r in rows: f.write(json.dumps(r) + "\n")
print("sample written:", len(rows))
