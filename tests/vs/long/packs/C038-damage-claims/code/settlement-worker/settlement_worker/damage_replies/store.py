"""The store of the credit notes of the carriers."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS credits (
    id TEXT PRIMARY KEY, claim TEXT NOT NULL, carrier TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL,
    via TEXT NOT NULL, reason TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
