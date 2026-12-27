"""The store of the price lists of the rivals."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
    article TEXT PRIMARY KEY, name TEXT NOT NULL, pack INTEGER NOT NULL, unit TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS offers (
    list INTEGER NOT NULL, rival TEXT NOT NULL, day TEXT NOT NULL, article TEXT NOT NULL, cents INTEGER NOT NULL,
    off TEXT, PRIMARY KEY (list, article));
CREATE INDEX IF NOT EXISTS offers_of_a_day ON offers (article, day);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
