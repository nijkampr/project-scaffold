"""The store of the hours figures."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS totals (driver TEXT NOT NULL, day TEXT NOT NULL, minutes INTEGER NOT NULL,
    PRIMARY KEY (driver, day));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def stints(path):
    """The store of the clocks, to read."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn
