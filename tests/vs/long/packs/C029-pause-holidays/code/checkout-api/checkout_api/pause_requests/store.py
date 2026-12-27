"""The store of pause_requests."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS inbox (n INTEGER PRIMARY KEY, kind TEXT NOT NULL, pause TEXT NOT NULL, customer TEXT NOT NULL,
    from_day TEXT, until TEXT, by TEXT NOT NULL, app TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS pauses (id TEXT PRIMARY KEY, customer TEXT NOT NULL, first_day TEXT NOT NULL,
    last_day TEXT NOT NULL, state TEXT NOT NULL, made TEXT NOT NULL, changed TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS pauses_customer ON pauses (customer);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
