"""
metadata.py — OPTIONAL online lookups.

This file is only touched if the user clicks "Fetch details online" for a
specific item. If you never click that button, this file is never imported
in a way that hits the network, and the app is 100% offline.

Sources used (each has a generous free tier):
  - Books  -> Open Library (openlibrary.org)   — no API key needed
  - Movies/TV -> TMDB (themoviedb.org)         — needs a free API key
  - Games  -> RAWG (rawg.io)                   — needs a free API key

To enable movie/TV/game auto-fetch, put your keys in config.py (see
config_example.py). Book lookup works immediately with no setup.
"""

import requests

try:
    from config import TMDB_API_KEY, RAWG_API_KEY
except ImportError:
    TMDB_API_KEY = ""
    RAWG_API_KEY = ""


def fetch_book(title: str) -> dict:
    """Open Library search — no API key required."""
    try:
        r = requests.get(
            "https://openlibrary.org/search.json",
            params={"title": title, "limit": 1},
            timeout=6,
        )
        r.raise_for_status()
        docs = r.json().get("docs", [])
        if not docs:
            return {}
        d = docs[0]
        cover_url = ""
        if d.get("cover_i"):
            cover_url = f"https://covers.openlibrary.org/b/id/{d['cover_i']}-L.jpg"
        return {
            "title": d.get("title", title),
            "creator": ", ".join(d.get("author_name", [])[:2]),
            "year": d.get("first_publish_year", ""),
            "genre": ", ".join(d.get("subject", [])[:3]),
            "cover_url": cover_url,
        }
    except Exception as e:
        return {"error": str(e)}


def fetch_movie_or_tv(title: str, media_type: str) -> dict:
    """TMDB search — requires TMDB_API_KEY in config.py."""
    if not TMDB_API_KEY:
        return {"error": "No TMDB API key set in config.py"}
    endpoint = "movie" if media_type == "movie" else "tv"
    try:
        r = requests.get(
            f"https://api.themoviedb.org/3/search/{endpoint}",
            params={"api_key": TMDB_API_KEY, "query": title},
            timeout=6,
        )
        r.raise_for_status()
        results = r.json().get("results", [])
        if not results:
            return {}
        d = results[0]
        name = d.get("title") or d.get("name", title)
        date = d.get("release_date") or d.get("first_air_date") or ""
        cover_url = (
            f"https://image.tmdb.org/t/p/w500{d['poster_path']}"
            if d.get("poster_path") else ""
        )
        return {
            "title": name,
            "year": date[:4] if date else "",
            "genre": "",  # TMDB genre needs a second lookup by genre_ids; kept simple here
            "cover_url": cover_url,
        }
    except Exception as e:
        return {"error": str(e)}


def fetch_game(title: str) -> dict:
    """RAWG search — requires RAWG_API_KEY in config.py."""
    if not RAWG_API_KEY:
        return {"error": "No RAWG API key set in config.py"}
    try:
        r = requests.get(
            "https://api.rawg.io/api/games",
            params={"key": RAWG_API_KEY, "search": title, "page_size": 1},
            timeout=6,
        )
        r.raise_for_status()
        results = r.json().get("results", [])
        if not results:
            return {}
        d = results[0]
        return {
            "title": d.get("name", title),
            "year": (d.get("released") or "")[:4],
            "genre": ", ".join(g["name"] for g in d.get("genres", [])[:3]),
            "platform": ", ".join(p["platform"]["name"] for p in d.get("platforms", [])[:2]),
            "cover_url": d.get("background_image", ""),
        }
    except Exception as e:
        return {"error": str(e)}


def download_cover(cover_url: str, save_path: str) -> bool:
    try:
        r = requests.get(cover_url, timeout=8)
        r.raise_for_status()
        with open(save_path, "wb") as f:
            f.write(r.content)
        return True
    except Exception:
        return False
