"""The store of the matches."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS matches (
    month TEXT NOT NULL, charity TEXT NOT NULL, order_no TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL,
    PRIMARY KEY (month, charity, order_no));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
