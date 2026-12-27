"""The store of the price list."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS changes (
    id TEXT PRIMARY KEY, sku TEXT NOT NULL, name TEXT NOT NULL, per TEXT NOT NULL, cents INTEGER NOT NULL,
    multi INTEGER NOT NULL DEFAULT 1, multi_cents INTEGER, starts TEXT NOT NULL, entered TEXT NOT NULL, buyer TEXT NOT NULL,
    state TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS changes_of_goods ON changes (sku, starts);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
