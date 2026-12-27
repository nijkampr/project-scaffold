"""The store of refer costs."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, invite TEXT NOT NULL, grant_id TEXT, kind TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL,
    corrects TEXT REFERENCES entries (id));
CREATE INDEX IF NOT EXISTS entries_of_an_invite ON entries (invite);
CREATE TABLE IF NOT EXISTS statements (
    id TEXT PRIMARY KEY, week TEXT NOT NULL, cents INTEGER NOT NULL, sent_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
