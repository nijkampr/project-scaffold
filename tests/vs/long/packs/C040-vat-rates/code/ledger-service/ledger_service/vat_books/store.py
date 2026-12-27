"""The store of the books: an entry per receipt and rate."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, ref TEXT NOT NULL, order_no TEXT NOT NULL, kind TEXT NOT NULL, shop TEXT NOT NULL,
    percent INTEGER NOT NULL, cents INTEGER NOT NULL, vat INTEGER NOT NULL, day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS entries_of_a_ref ON entries (ref);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM " + table).fetchone()[0])
