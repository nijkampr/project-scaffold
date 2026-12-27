"""The store of the return: the figures per month and box, and how far the run came."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS figures (
    month TEXT NOT NULL, box TEXT NOT NULL, cents INTEGER NOT NULL, vat INTEGER NOT NULL, PRIMARY KEY (month, box));
CREATE TABLE IF NOT EXISTS position (name TEXT PRIMARY KEY, value INTEGER NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
