"""The store of the staff prices: what was passed on for each order line."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS priced (
    order_no TEXT NOT NULL, line INTEGER NOT NULL, staff TEXT NOT NULL, sku TEXT NOT NULL, cents INTEGER NOT NULL,
    eligible INTEGER NOT NULL, entitled INTEGER NOT NULL, at TEXT NOT NULL, PRIMARY KEY (order_no, line));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
