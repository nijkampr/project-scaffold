"""The store of the payments to the staff."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS payments (
    staff TEXT NOT NULL, day TEXT NOT NULL, cents INTEGER NOT NULL, PRIMARY KEY (staff, day));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
