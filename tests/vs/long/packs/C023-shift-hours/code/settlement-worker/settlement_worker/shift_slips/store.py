"""The store of the slips."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS slips (driver TEXT NOT NULL, week TEXT NOT NULL, minutes INTEGER NOT NULL, cents INTEGER NOT NULL,
    sent_on TEXT NOT NULL, PRIMARY KEY (driver, week));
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
