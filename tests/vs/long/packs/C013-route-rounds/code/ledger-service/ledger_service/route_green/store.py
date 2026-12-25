"""The store of the distances driven."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS readings (
    id TEXT PRIMARY KEY, round TEXT NOT NULL, km INTEGER NOT NULL, source TEXT NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS readings_of_a_round ON readings (round);
CREATE TABLE IF NOT EXISTS driven (round TEXT PRIMARY KEY, day TEXT NOT NULL, km INTEGER NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
