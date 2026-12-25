"""The store of the letters about points."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS moves (
    id TEXT PRIMARY KEY, account TEXT NOT NULL, kind TEXT NOT NULL, points INTEGER NOT NULL, day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS moves_of_an_account ON moves (account);
CREATE TABLE IF NOT EXISTS letters (
    id TEXT PRIMARY KEY, account TEXT NOT NULL, month TEXT NOT NULL, points INTEGER NOT NULL, sent_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM " + table).fetchone()[0])
