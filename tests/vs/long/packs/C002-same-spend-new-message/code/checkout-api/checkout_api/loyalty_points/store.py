"""The store of the loyalty points."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS points (
    id TEXT PRIMARY KEY, member TEXT NOT NULL, points INTEGER NOT NULL, event TEXT NOT NULL, order_id TEXT NOT NULL,
    at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS points_by_event ON points (event);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
