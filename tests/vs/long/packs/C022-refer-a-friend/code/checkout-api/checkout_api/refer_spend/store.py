"""The store of refer spend."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS spends (
    order_no TEXT PRIMARY KEY, grant_id TEXT NOT NULL UNIQUE, account TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
