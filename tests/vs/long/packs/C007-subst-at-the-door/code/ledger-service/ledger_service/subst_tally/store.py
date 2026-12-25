"""The store of the tally."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS movements (
    seq INTEGER PRIMARY KEY, pick TEXT NOT NULL, article TEXT NOT NULL, packs INTEGER NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS totals (
    day TEXT NOT NULL, article TEXT NOT NULL, packs INTEGER NOT NULL, PRIMARY KEY (day, article));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
