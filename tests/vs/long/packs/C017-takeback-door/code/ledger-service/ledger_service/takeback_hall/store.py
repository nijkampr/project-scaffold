"""The store of the scans of the hall."""
import sqlite3

SCHEMA = """

CREATE TABLE IF NOT EXISTS scans (
    id TEXT PRIMARY KEY, msg TEXT NOT NULL UNIQUE, scanner TEXT NOT NULL, order_no TEXT NOT NULL, sku TEXT NOT NULL,
    qty INTEGER NOT NULL, day TEXT NOT NULL, at TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM " + table).fetchone()[0])
