"""The store of the prices for the app."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS changes (
    id TEXT PRIMARY KEY, sku TEXT NOT NULL, name TEXT NOT NULL, per TEXT NOT NULL, cents INTEGER NOT NULL,
    multi INTEGER NOT NULL DEFAULT 1, multi_cents INTEGER, starts TEXT NOT NULL, entered TEXT NOT NULL, state TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS feed (
    change TEXT PRIMARY KEY, sku TEXT NOT NULL, cents INTEGER NOT NULL, multi INTEGER NOT NULL, multi_cents INTEGER,
    from_at TEXT NOT NULL, made_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
