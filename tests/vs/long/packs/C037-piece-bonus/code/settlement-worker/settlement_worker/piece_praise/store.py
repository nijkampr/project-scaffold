"""The points."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS points (order_no TEXT NOT NULL, line INTEGER NOT NULL, picker TEXT NOT NULL, day TEXT NOT NULL,
    PRIMARY KEY (order_no, line));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
