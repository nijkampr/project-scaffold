"""The store of the tallies."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS tallies (day TEXT NOT NULL, district TEXT NOT NULL, changes INTEGER NOT NULL, PRIMARY KEY (day, district));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
