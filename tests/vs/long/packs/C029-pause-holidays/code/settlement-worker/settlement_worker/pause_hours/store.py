"""The store of pause_hours."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS kept (id TEXT PRIMARY KEY, customer TEXT NOT NULL, day TEXT NOT NULL, hour INTEGER NOT NULL,
    state TEXT NOT NULL, changed TEXT NOT NULL, UNIQUE (customer, day));
CREATE TABLE IF NOT EXISTS seen (pause TEXT PRIMARY KEY, first_day TEXT NOT NULL, last_day TEXT NOT NULL,
    state TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
