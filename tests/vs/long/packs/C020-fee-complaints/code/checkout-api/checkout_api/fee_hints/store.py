"""The store of fee_hints."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS baskets (order_no TEXT PRIMARY KEY, customer TEXT NOT NULL, kind TEXT NOT NULL,
    goods INTEGER NOT NULL, off INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS hints (order_no TEXT PRIMARY KEY, short_cents INTEGER NOT NULL, sent_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
