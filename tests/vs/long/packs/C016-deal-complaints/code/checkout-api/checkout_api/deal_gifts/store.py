"""The store of deal_gifts."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS codes (
    code TEXT PRIMARY KEY, sku TEXT NOT NULL, state TEXT NOT NULL, order_no TEXT);
CREATE TABLE IF NOT EXISTS orders (
    order_no TEXT PRIMARY KEY, code TEXT NOT NULL, gift TEXT, asked_at TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
