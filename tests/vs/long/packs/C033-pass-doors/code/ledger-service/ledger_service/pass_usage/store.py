"""The store of the free deliveries of the days."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS moves (
    seq INTEGER PRIMARY KEY, kind TEXT NOT NULL, order_no TEXT NOT NULL, shop TEXT NOT NULL, day TEXT NOT NULL,
    at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS moves_of_a_day ON moves (day);
CREATE TABLE IF NOT EXISTS counts (day TEXT PRIMARY KEY, free INTEGER NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
