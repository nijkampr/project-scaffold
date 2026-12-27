"""The store of the pickup counters."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS lines (
    pick TEXT PRIMARY KEY, order_no TEXT NOT NULL, packs INTEGER NOT NULL, short INTEGER NOT NULL, cents_each INTEGER NOT NULL,
    sub_qty INTEGER NOT NULL, sub_cents INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS payments (order_no TEXT PRIMARY KEY, cents INTEGER NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
