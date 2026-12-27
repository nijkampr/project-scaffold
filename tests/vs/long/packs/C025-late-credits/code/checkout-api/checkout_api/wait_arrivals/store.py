"""The store of the arrivals."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS arrivals (
    drop_id TEXT PRIMARY KEY, msg TEXT NOT NULL, arrived TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
