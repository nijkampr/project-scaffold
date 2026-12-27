"""The money that came in for cards."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS days (
    day TEXT NOT NULL, seller TEXT NOT NULL, cents INTEGER NOT NULL, PRIMARY KEY (day, seller));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
