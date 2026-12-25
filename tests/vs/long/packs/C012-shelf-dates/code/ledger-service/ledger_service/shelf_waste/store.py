"""The store of what the halls throw out."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS reports (id TEXT PRIMARY KEY, lot TEXT NOT NULL, hall TEXT NOT NULL, packs INTEGER NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS waste (lot TEXT NOT NULL, day TEXT NOT NULL, hall TEXT NOT NULL, packs INTEGER NOT NULL,
    PRIMARY KEY (lot, day));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
