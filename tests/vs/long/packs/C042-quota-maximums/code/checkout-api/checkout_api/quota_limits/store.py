"""The store of the maximums, as the buyers have them today."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS limits (
    hall TEXT NOT NULL, product TEXT NOT NULL, units INTEGER NOT NULL, by_whom TEXT NOT NULL,
    PRIMARY KEY (hall, product));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
