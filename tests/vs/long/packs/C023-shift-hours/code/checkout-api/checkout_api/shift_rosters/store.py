"""The store of the rosters."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS rosters (id TEXT PRIMARY KEY, driver TEXT NOT NULL, day TEXT NOT NULL, start TEXT NOT NULL,
    end TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS reminders (roster TEXT PRIMARY KEY REFERENCES rosters (id), sent_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
