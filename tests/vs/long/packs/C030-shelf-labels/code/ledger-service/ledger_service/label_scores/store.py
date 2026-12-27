"""The store of the radio figures."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS feed (msg TEXT PRIMARY KEY, shop TEXT NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS scores (day TEXT NOT NULL, shop TEXT NOT NULL, messages INTEGER NOT NULL, PRIMARY KEY (day, shop));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
