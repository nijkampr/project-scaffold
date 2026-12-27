"""The store of pause_books."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (id TEXT PRIMARY KEY, shop TEXT NOT NULL, kind TEXT NOT NULL, ref TEXT NOT NULL,
    customer TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL, booked TEXT NOT NULL, corrects TEXT);
CREATE INDEX IF NOT EXISTS entries_ref ON entries (ref);
CREATE TABLE IF NOT EXISTS statements (id TEXT PRIMARY KEY, shop TEXT NOT NULL, week TEXT NOT NULL,
    cents INTEGER NOT NULL, sent_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
