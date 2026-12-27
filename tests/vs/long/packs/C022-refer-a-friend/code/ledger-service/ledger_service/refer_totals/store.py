"""The store of refer totals."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS totals (day TEXT NOT NULL, depot TEXT NOT NULL, deliveries INTEGER NOT NULL,
    PRIMARY KEY (day, depot));
CREATE TABLE IF NOT EXISTS position (name TEXT PRIMARY KEY, value INTEGER NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
