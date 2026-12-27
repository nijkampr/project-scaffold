"""The cards that were sold."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS sales (
    card TEXT PRIMARY KEY, seller TEXT NOT NULL, buyer TEXT NOT NULL, face_cents INTEGER NOT NULL, paid_cents INTEGER NOT NULL,
    day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
