"""The store of the passes that were sold."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS passes (
    id TEXT PRIMARY KEY, holder TEXT NOT NULL, plan TEXT NOT NULL, from_day TEXT NOT NULL, until_day TEXT NOT NULL,
    cents INTEGER NOT NULL, sold_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS passes_of_a_member ON passes (holder);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
