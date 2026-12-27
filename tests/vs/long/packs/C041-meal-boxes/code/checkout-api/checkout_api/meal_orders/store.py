"""The store of the meal box orders."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY, box TEXT NOT NULL, portions INTEGER NOT NULL, day TEXT NOT NULL, cents INTEGER NOT NULL,
    placed_at TEXT NOT NULL, state TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS orders_of_a_day ON orders (day);
CREATE TABLE IF NOT EXISTS adjustments (
    id TEXT PRIMARY KEY, order_id TEXT NOT NULL REFERENCES orders (id), cents INTEGER NOT NULL, who TEXT NOT NULL,
    made_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
