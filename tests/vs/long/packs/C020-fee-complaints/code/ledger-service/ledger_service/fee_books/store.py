"""The store of fee_books."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS taken (msg TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS messages (
    msg TEXT PRIMARY KEY, source TEXT NOT NULL, order_no TEXT NOT NULL, kind TEXT NOT NULL, cents INTEGER NOT NULL,
    day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, source TEXT NOT NULL, order_no TEXT NOT NULL, kind TEXT NOT NULL, cents INTEGER NOT NULL,
    day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS entries_of_an_order ON entries (order_no);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "BK-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM entries").fetchone()[0]
