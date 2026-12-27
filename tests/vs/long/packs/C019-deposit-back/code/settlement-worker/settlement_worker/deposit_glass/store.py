"""The store of deposit glass."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS lots (
    msg TEXT PRIMARY KEY, depot TEXT NOT NULL, bottles INTEGER NOT NULL, at TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
