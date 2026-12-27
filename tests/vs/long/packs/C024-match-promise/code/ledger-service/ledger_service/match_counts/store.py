"""The store of the counts of the rivals."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS ours (article TEXT PRIMARY KEY, cents INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS shown (
    list INTEGER NOT NULL, rival TEXT NOT NULL, day TEXT NOT NULL, article TEXT NOT NULL, cents INTEGER NOT NULL,
    PRIMARY KEY (list, article));
CREATE TABLE IF NOT EXISTS counts (day TEXT NOT NULL, rival TEXT NOT NULL, cheaper INTEGER NOT NULL, PRIMARY KEY (day, rival));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
