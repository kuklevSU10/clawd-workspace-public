"""
Shared SQLite cache for revit-docs-mcp.

All cache tables live in cache/docs.db.
Provides get/set with TTL support.
"""
import sqlite3
import json
import time
import os

# Path to cache database
_CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "cache")
_CACHE_DB = os.path.join(_CACHE_DIR, "docs.db")


def _get_conn() -> sqlite3.Connection:
    """Get a connection to the cache database, creating tables if needed."""
    os.makedirs(_CACHE_DIR, exist_ok=True)
    conn = sqlite3.connect(_CACHE_DB)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS kv_cache (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            created_at REAL NOT NULL
        )
    """)
    conn.commit()
    return conn


def cache_get(key: str, ttl_seconds: float) -> dict | list | None:
    """
    Get a cached value by key.
    Returns None if not found or expired.
    """
    conn = _get_conn()
    try:
        row = conn.execute(
            "SELECT value, created_at FROM kv_cache WHERE key = ?",
            (key,)
        ).fetchone()
        if row is None:
            return None
        value_json, created_at = row
        if time.time() - created_at > ttl_seconds:
            # Expired - delete and return None
            conn.execute("DELETE FROM kv_cache WHERE key = ?", (key,))
            conn.commit()
            return None
        return json.loads(value_json)
    finally:
        conn.close()


def cache_set(key: str, value: dict | list) -> None:
    """Store a value in the cache."""
    conn = _get_conn()
    try:
        conn.execute(
            "INSERT OR REPLACE INTO kv_cache (key, value, created_at) VALUES (?, ?, ?)",
            (key, json.dumps(value, ensure_ascii=False), time.time())
        )
        conn.commit()
    finally:
        conn.close()
