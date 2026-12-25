"""The store of the weighing fees the shops pay."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS settled (
    ref TEXT PRIMARY KEY, order_no TEXT NOT NULL, shop TEXT NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS fees (order_no TEXT PRIMARY KEY, shop TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
