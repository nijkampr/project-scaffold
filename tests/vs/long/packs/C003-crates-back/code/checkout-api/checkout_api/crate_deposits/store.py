"""The store of the crate deposits."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS deposits (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, shop TEXT NOT NULL, size TEXT NOT NULL, crates INTEGER NOT NULL,
    cents_each INTEGER NOT NULL, day TEXT NOT NULL, at TEXT NOT NULL, UNIQUE (order_no, size));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
