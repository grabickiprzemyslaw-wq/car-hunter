import sqlite3
from datetime import datetime

DB_PATH = "seen_cars.db"


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS seen_listings (
                url TEXT PRIMARY KEY,
                source TEXT,
                title TEXT,
                price INTEGER,
                score INTEGER,
                seen_at TEXT
            )
        """)


def is_seen(url: str) -> bool:
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute(
            "SELECT 1 FROM seen_listings WHERE url = ?", (url,)
        ).fetchone()
        return row is not None


def mark_seen(url: str, source: str, title: str, price: int, score: int):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO seen_listings (url, source, title, price, score, seen_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (url, source, title, price, score, datetime.utcnow().isoformat()),
        )
