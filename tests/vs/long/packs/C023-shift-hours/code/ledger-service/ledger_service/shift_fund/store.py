"""The store of the sector fund."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS contributions (
    ref TEXT PRIMARY KEY, carrier TEXT NOT NULL, driver TEXT NOT NULL, from_at TEXT NOT NULL, work_day TEXT NOT NULL,
    cents INTEGER NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def lines(path):
    """The store of the driver pay, to read."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn
