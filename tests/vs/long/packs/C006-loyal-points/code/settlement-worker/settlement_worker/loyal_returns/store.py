"""The store of the goods that came back and their points."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS given (
    order_no TEXT PRIMARY KEY, account TEXT NOT NULL, points INTEGER NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS returns (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, account TEXT NOT NULL, cents INTEGER NOT NULL, how TEXT NOT NULL,
    state TEXT NOT NULL, day TEXT NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS returns_that_are_open ON returns (state, day);
CREATE TABLE IF NOT EXISTS takes (
    id TEXT PRIMARY KEY, return_id TEXT NOT NULL REFERENCES returns (id), account TEXT NOT NULL, points INTEGER NOT NULL,
    day TEXT NOT NULL, who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM " + table).fetchone()[0])
