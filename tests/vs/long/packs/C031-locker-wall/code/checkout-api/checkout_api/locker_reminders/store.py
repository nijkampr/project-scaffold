"""The store of the reminders."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS puts (id TEXT PRIMARY KEY, parcel TEXT NOT NULL, wall TEXT NOT NULL, box INTEGER NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS done (parcel TEXT PRIMARY KEY, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS reminders (parcel TEXT PRIMARY KEY, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
