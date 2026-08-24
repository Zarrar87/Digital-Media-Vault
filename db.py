"""
db.py — SQLite data layer for MediaVault.

Everything lives in one local file: mediavault.db (created next to the app).
No internet connection is required for anything in this file — it's pure
local storage. This is what makes the app "fully offline": once an item is
saved here, it's on your disk forever, no matter what.
"""

import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mediavault.db")
COVERS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "covers")
os.makedirs(COVERS_DIR, exist_ok=True)


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            media_type TEXT NOT NULL,       -- movie, tv, game, book, album
            title TEXT NOT NULL,
            creator TEXT,                   -- director / studio / author / artist
            cast_or_crew TEXT,               -- comma separated actors/characters
            genre TEXT,
            platform TEXT,                   -- Netflix, Steam, PS5, Kindle, etc.
            year INTEGER,                    -- release year
            rating INTEGER NOT NULL,         -- 1-10, drives rarity
            rarity TEXT NOT NULL,
            notes TEXT,                      -- personal note / memory (card back)
            cover_path TEXT,                 -- local path to cover image, or empty
            date_finished TEXT,              -- when the user finished it
            date_added TEXT NOT NULL,        -- when logged into MediaVault
            is_rewatch INTEGER DEFAULT 0,
            spoiler_hidden INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()


def rarity_for_rating(rating: int) -> str:
    if rating <= 4:
        return "Common"
    elif rating <= 6:
        return "Uncommon"
    elif rating == 7:
        return "Rare"
    elif rating == 8:
        return "Epic"
    elif rating == 9:
        return "Mythic"
    else:
        return "Legendary"


def add_item(data: dict) -> int:
    conn = get_conn()
    data = dict(data)
    data["rarity"] = rarity_for_rating(int(data["rating"]))
    data["date_added"] = datetime.now().strftime("%Y-%m-%d")
    cols = ", ".join(data.keys())
    placeholders = ", ".join(["?"] * len(data))
    cur = conn.execute(
        f"INSERT INTO items ({cols}) VALUES ({placeholders})",
        list(data.values()),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return new_id


def update_item(item_id: int, data: dict):
    conn = get_conn()
    data = dict(data)
    if "rating" in data:
        data["rarity"] = rarity_for_rating(int(data["rating"]))
    set_clause = ", ".join(f"{k} = ?" for k in data.keys())
    conn.execute(
        f"UPDATE items SET {set_clause} WHERE id = ?",
        list(data.values()) + [item_id],
    )
    conn.commit()
    conn.close()


def delete_item(item_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()


def get_all_items(order_by="date_added DESC"):
    conn = get_conn()
    rows = conn.execute(f"SELECT * FROM items ORDER BY {order_by}").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_item(item_id: int):
    conn = get_conn()
    row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def search_items(query: str = "", media_type: str = "All", min_rating: int = 1,
                  genre: str = "", platform: str = ""):
    conn = get_conn()
    sql = "SELECT * FROM items WHERE rating >= ?"
    params = [min_rating]

    if media_type and media_type != "All":
        sql += " AND media_type = ?"
        params.append(media_type)

    if query:
        sql += """ AND (title LIKE ? OR creator LIKE ? OR cast_or_crew LIKE ?
                   OR genre LIKE ? OR platform LIKE ?)"""
        like = f"%{query}%"
        params += [like, like, like, like, like]

    if genre:
        sql += " AND genre LIKE ?"
        params.append(f"%{genre}%")

    if platform:
        sql += " AND platform LIKE ?"
        params.append(f"%{platform}%")

    sql += " ORDER BY rating DESC, date_finished DESC"
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_stats():
    conn = get_conn()
    total = conn.execute("SELECT COUNT(*) c FROM items").fetchone()["c"]
    by_type = conn.execute(
        "SELECT media_type, COUNT(*) c FROM items GROUP BY media_type"
    ).fetchall()
    avg_rating = conn.execute("SELECT AVG(rating) a FROM items").fetchone()["a"]
    legendary = conn.execute(
        "SELECT COUNT(*) c FROM items WHERE rarity='Legendary'"
    ).fetchone()["c"]
    conn.close()
    return {
        "total": total,
        "by_type": {r["media_type"]: r["c"] for r in by_type},
        "avg_rating": round(avg_rating, 1) if avg_rating else 0,
        "legendary": legendary,
    }
