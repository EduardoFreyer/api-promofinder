import sqlite3
import os
from datetime import datetime, timedelta
from pathlib import Path

DB_PATH = Path(__file__).parent / "price_history.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    conn = get_connection()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS price_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id TEXT NOT NULL,
            product_title TEXT NOT NULL,
            price REAL NOT NULL,
            seller_name TEXT,
            source TEXT NOT NULL,
            recorded_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        CREATE INDEX IF NOT EXISTS idx_product_id ON price_records(product_id);
        CREATE INDEX IF NOT EXISTS idx_recorded_at ON price_records(recorded_at);
    """)
    conn.close()


def save_price(product_id: str, title: str, price: float, seller: str, source: str):
    conn = get_connection()
    today = datetime.now().strftime("%Y-%m-%d")
    existing = conn.execute(
        "SELECT id FROM price_records WHERE product_id = ? AND date(recorded_at) = ?",
        (product_id, today),
    ).fetchone()
    if not existing:
        conn.execute(
            "INSERT INTO price_records (product_id, product_title, price, seller_name, source, recorded_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (product_id, title, price, seller, source, datetime.now().isoformat()),
        )
        conn.commit()
    conn.close()


def get_price_history(product_id: str, months: int = 3) -> list[dict]:
    conn = get_connection()
    cutoff = (datetime.now() - timedelta(days=months * 30)).isoformat()
    rows = conn.execute(
        "SELECT price, recorded_at FROM price_records "
        "WHERE product_id = ? AND recorded_at >= ? ORDER BY recorded_at",
        (product_id, cutoff),
    ).fetchall()
    conn.close()
    return [{"price": r["price"], "date": r["recorded_at"]} for r in rows]


def get_latest_price(product_id: str) -> float | None:
    conn = get_connection()
    row = conn.execute(
        "SELECT price FROM price_records WHERE product_id = ? ORDER BY recorded_at DESC LIMIT 1",
        (product_id,)
    ).fetchone()
    conn.close()
    return row["price"] if row else None


def get_price_history_by_title(search_term: str, months: int = 3) -> list[dict]:
    conn = get_connection()
    cutoff = (datetime.now() - timedelta(days=months * 30)).isoformat()
    pattern = f"%{search_term}%"
    rows = conn.execute(
        "SELECT product_id, product_title, price, recorded_at FROM price_records "
        "WHERE product_title LIKE ? AND recorded_at >= ? ORDER BY recorded_at",
        (pattern, cutoff),
    ).fetchall()
    conn.close()
    return [
        {"product_id": r["product_id"], "title": r["product_title"], "price": r["price"], "date": r["recorded_at"]}
        for r in rows
    ]


init_db()
