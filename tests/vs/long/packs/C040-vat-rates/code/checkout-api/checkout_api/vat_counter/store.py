"""The store of the counter: a receipt, and what it has at each rate."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS receipts (
    id TEXT PRIMARY KEY, point TEXT NOT NULL, shop TEXT NOT NULL, day TEXT NOT NULL, cents INTEGER NOT NULL,
    vat INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS taxes (
    receipt TEXT NOT NULL REFERENCES receipts (id), percent INTEGER NOT NULL, cents INTEGER NOT NULL,
    vat INTEGER NOT NULL, PRIMARY KEY (receipt, percent));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM " + table).fetchone()[0])
