import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from .config import get_settings


def _sqlite_path() -> Path:
    database_url = get_settings().database_url
    if database_url.startswith("sqlite:///"):
        return Path(database_url.replace("sqlite:///", "", 1))
    return Path("stocksense.db")


def init_db() -> None:
    db_path = _sqlite_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analysis_cache (
                cache_key TEXT PRIMARY KEY,
                query TEXT NOT NULL,
                payload TEXT NOT NULL,
                created_at INTEGER NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analysis_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query TEXT NOT NULL,
                symbol TEXT,
                recommendation TEXT,
                score REAL,
                created_at INTEGER NOT NULL
            )
            """
        )


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    init_db()
    conn = sqlite3.connect(_sqlite_path())
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def store_json(table_key: str, query: str, payload: dict[str, Any], created_at: int) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO analysis_cache (cache_key, query, payload, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (table_key, query, json.dumps(payload), created_at),
        )


def read_json(table_key: str) -> sqlite3.Row | None:
    with get_connection() as conn:
        return conn.execute(
            "SELECT cache_key, query, payload, created_at FROM analysis_cache WHERE cache_key = ?",
            (table_key,),
        ).fetchone()


def record_event(query: str, symbol: str | None, recommendation: str, score: float, created_at: int) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO analysis_events (query, symbol, recommendation, score, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (query, symbol, recommendation, score, created_at),
        )

