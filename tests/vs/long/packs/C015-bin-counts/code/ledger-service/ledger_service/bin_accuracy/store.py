"""The store of the figures of the counting."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS lines (line TEXT PRIMARY KEY, hall TEXT NOT NULL, bin TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS figures (day TEXT NOT NULL, hall TEXT NOT NULL, lines INTEGER NOT NULL, PRIMARY KEY (day, hall));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
