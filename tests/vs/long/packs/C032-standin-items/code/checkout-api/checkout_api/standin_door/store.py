"""The store of the stand-ins handed back."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS refusals (
    msg TEXT PRIMARY KEY, pick TEXT NOT NULL, order_no TEXT NOT NULL, packs INTEGER NOT NULL, reason TEXT NOT NULL,
    at TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
