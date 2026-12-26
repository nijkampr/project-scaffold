"""The store of the missing packs."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS missing (
    msg TEXT PRIMARY KEY, order_no TEXT NOT NULL, line INTEGER NOT NULL, packs INTEGER NOT NULL, at TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'taken');
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
