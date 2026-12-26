"""The store of the gift plans."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS gifts (
    id TEXT PRIMARY KEY, buyer TEXT NOT NULL, cents INTEGER NOT NULL, from_day TEXT NOT NULL, days INTEGER NOT NULL,
    returned_on TEXT);
CREATE TABLE IF NOT EXISTS refunds (
    gift TEXT PRIMARY KEY REFERENCES gifts (id), cents INTEGER NOT NULL, made_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
