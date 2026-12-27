"""The store of the counts."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS movements (
    seq INTEGER PRIMARY KEY, ref TEXT NOT NULL, stamps INTEGER NOT NULL, sold_on TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS counts (day TEXT PRIMARY KEY, stamps INTEGER NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
