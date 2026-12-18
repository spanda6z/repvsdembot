import sqlite3
from pathlib import Path

from app.config import settings

DB_PATH = Path(settings.database_path)


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.execute("CREATE TABLE IF NOT EXISTS bot_settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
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


def _ensure_alchemy_tables(connection: sqlite3.Connection) -> None:
    connection.execute(
        """CREATE TABLE IF NOT EXISTS alchemy_seen_signatures (
            signature TEXT PRIMARY KEY,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    connection.execute(
        """CREATE TABLE IF NOT EXISTS alchemy_initialized_mints (
            mint TEXT PRIMARY KEY,
            initialized_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )"""
    )


def alchemy_is_initialized(mint: str) -> bool:
    with _connect() as connection:
        _ensure_alchemy_tables(connection)
        return connection.execute(
            "SELECT 1 FROM alchemy_initialized_mints WHERE mint = ?", (mint,)
        ).fetchone() is not None


def alchemy_mark_initialized(mint: str) -> None:
    with _connect() as connection:
        _ensure_alchemy_tables(connection)
        connection.execute(
            "INSERT OR IGNORE INTO alchemy_initialized_mints(mint) VALUES(?)", (mint,)
        )


def alchemy_signature_seen(signature: str) -> bool:
    with _connect() as connection:
        _ensure_alchemy_tables(connection)
        return connection.execute(
            "SELECT 1 FROM alchemy_seen_signatures WHERE signature = ?", (signature,)
        ).fetchone() is not None


def alchemy_mark_signature(signature: str) -> None:
    with _connect() as connection:
        _ensure_alchemy_tables(connection)
        connection.execute(
            "INSERT OR IGNORE INTO alchemy_seen_signatures(signature) VALUES(?)", (signature,)
        )


def set_setting(key: str, value: str) -> None:
    with _connect() as connection:
        connection.execute(
            "INSERT INTO bot_settings(key, value) VALUES(?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, str(value)),
        )


def get_setting(key: str, default: str) -> str:
    with _connect() as connection:
        row = connection.execute("SELECT value FROM bot_settings WHERE key = ?", (key,)).fetchone()
        return row[0] if row else default
