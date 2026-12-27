"""The store of the reports."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS reports (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, carrier TEXT NOT NULL, name TEXT NOT NULL, pieces INTEGER NOT NULL,
    kind TEXT NOT NULL, source TEXT NOT NULL, delivered_at TEXT NOT NULL, at TEXT NOT NULL, in_time INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS reports_of_an_order ON reports (order_no);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
