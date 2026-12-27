"""What came in from the surcharge, and the entries of the halls."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS incoming (
    line TEXT PRIMARY KEY, round TEXT NOT NULL, hall TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, ref TEXT NOT NULL, hall TEXT NOT NULL, kind TEXT NOT NULL, cents INTEGER NOT NULL,
    day TEXT NOT NULL, corrects TEXT);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
