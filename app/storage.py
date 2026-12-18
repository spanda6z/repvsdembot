import sqlite3
from pathlib import Path

from app.config import settings

DB_PATH = Path(settings.database_path)


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.execute(
        """CREATE TABLE IF NOT EXISTS keyword_filters (
            keyword TEXT PRIMARY KEY,
            response TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    return connection


def add_filter(keyword: str, response: str) -> None:
    with _connect() as connection:
        connection.execute(
            "INSERT INTO keyword_filters(keyword, response) VALUES(?, ?) "
            "ON CONFLICT(keyword) DO UPDATE SET response=excluded.response",
            (keyword.strip().casefold(), response.strip()),
        )


def remove_filter(keyword: str) -> bool:
    with _connect() as connection:
        cursor = connection.execute(
            "DELETE FROM keyword_filters WHERE keyword = ?",
            (keyword.strip().casefold(),),
        )
        return cursor.rowcount > 0


def get_filter(keyword: str) -> str | None:
    with _connect() as connection:
        row = connection.execute(
            "SELECT response FROM keyword_filters WHERE keyword = ?",
            (keyword.strip().casefold(),),
        ).fetchone()
        return row[0] if row else None


def list_filters() -> list[tuple[str, str]]:
    with _connect() as connection:
        return connection.execute(
            "SELECT keyword, response FROM keyword_filters ORDER BY keyword"
        ).fetchall()
