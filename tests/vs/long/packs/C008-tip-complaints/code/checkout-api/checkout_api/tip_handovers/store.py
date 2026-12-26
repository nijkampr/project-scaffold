"""The store of the handovers."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    order_no TEXT PRIMARY KEY, driver TEXT NOT NULL, carrier TEXT NOT NULL, boxes INTEGER NOT NULL, msg TEXT NOT NULL,
    delivered_at TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
