"""The store of refer welcome."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS gifts (
    id TEXT PRIMARY KEY, invite TEXT NOT NULL UNIQUE, account TEXT NOT NULL, order_no TEXT NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS position (name TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
