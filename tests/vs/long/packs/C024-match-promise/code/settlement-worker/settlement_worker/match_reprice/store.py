"""The store of the price proposals."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS shelf (article TEXT PRIMARY KEY, cents INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS offers (
    list INTEGER NOT NULL, rival TEXT NOT NULL, day TEXT NOT NULL, article TEXT NOT NULL, cents INTEGER NOT NULL,
    off TEXT, PRIMARY KEY (list, article));
CREATE INDEX IF NOT EXISTS offers_of_a_day ON offers (article, day);
CREATE TABLE IF NOT EXISTS proposals (
    day TEXT NOT NULL, article TEXT NOT NULL, cents INTEGER NOT NULL, PRIMARY KEY (day, article));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
