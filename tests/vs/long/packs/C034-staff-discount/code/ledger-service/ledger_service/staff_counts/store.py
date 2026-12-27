"""The store of the counted returns."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS returns (id TEXT PRIMARY KEY, order_no TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS counts (day TEXT PRIMARY KEY, orders INTEGER NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
