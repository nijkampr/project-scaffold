"""The store of the tips."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS gifts (
    order_no TEXT PRIMARY KEY, cents INTEGER NOT NULL, msg TEXT NOT NULL, seq INTEGER NOT NULL, changed_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS messages (
    msg TEXT PRIMARY KEY, order_no TEXT NOT NULL, cents INTEGER NOT NULL, seq INTEGER NOT NULL, at TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
