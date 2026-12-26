"""The store of the best-before promise of each order line."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (product TEXT PRIMARY KEY, grp TEXT NOT NULL, cents INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS lines (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, product TEXT NOT NULL, grp TEXT NOT NULL, hall TEXT NOT NULL,
    packs INTEGER NOT NULL, unit_cents INTEGER NOT NULL, cents INTEGER NOT NULL, promise_days INTEGER NOT NULL,
    marked INTEGER NOT NULL, again_of TEXT, day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS lines_of_an_order ON lines (order_no);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
