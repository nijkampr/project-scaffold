"""The store of the money-off vouchers."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS vouchers (
    id TEXT PRIMARY KEY, account TEXT NOT NULL, cents INTEGER NOT NULL, kind TEXT NOT NULL, day TEXT NOT NULL,
    added_on TEXT NOT NULL, state TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS vouchers_that_are_open ON vouchers (state, day);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM " + table).fetchone()[0])
