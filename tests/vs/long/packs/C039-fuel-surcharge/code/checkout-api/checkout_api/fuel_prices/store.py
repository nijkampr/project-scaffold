"""The price of each week."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS prices (week TEXT PRIMARY KEY, milli INTEGER NOT NULL, source TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
