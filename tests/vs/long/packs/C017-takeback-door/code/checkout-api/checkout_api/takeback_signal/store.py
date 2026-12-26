"""The store of the sendings."""
import sqlite3

SCHEMA = """

CREATE TABLE IF NOT EXISTS counts (
    handheld TEXT NOT NULL, day TEXT NOT NULL, sendings INTEGER NOT NULL, PRIMARY KEY (handheld, day));
CREATE TABLE IF NOT EXISTS seen (msg TEXT PRIMARY KEY);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
