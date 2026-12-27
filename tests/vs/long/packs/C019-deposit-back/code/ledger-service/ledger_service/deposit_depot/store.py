"""The store of deposit depot."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS counts (
    id TEXT PRIMARY KEY, depot TEXT NOT NULL, machine TEXT NOT NULL, sack TEXT NOT NULL, kind TEXT NOT NULL,
    containers INTEGER NOT NULL, at TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
