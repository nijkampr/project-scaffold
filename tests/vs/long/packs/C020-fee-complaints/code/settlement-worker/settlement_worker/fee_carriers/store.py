"""The store of fee_carriers."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS vans (delivery TEXT PRIMARY KEY, order_no TEXT NOT NULL, carrier TEXT NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS shares (order_no TEXT PRIMARY KEY, carrier TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
