"""The store of the lease days."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS vans (plate TEXT PRIMARY KEY, carrier TEXT NOT NULL, day_cents INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS days (plate TEXT NOT NULL, day TEXT NOT NULL, driven_by TEXT NOT NULL, PRIMARY KEY (plate, day));
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, account TEXT NOT NULL, plate TEXT NOT NULL, day TEXT NOT NULL, cents INTEGER NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
