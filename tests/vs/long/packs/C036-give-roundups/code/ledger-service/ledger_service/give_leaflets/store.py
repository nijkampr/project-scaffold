"""The store of the leaflets."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS leaflets (order_no TEXT PRIMARY KEY, day TEXT NOT NULL, charity TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
