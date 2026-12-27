"""The store of the reprints: what was printed again, and what it showed."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS prints (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, line TEXT NOT NULL, percent INTEGER NOT NULL, vat INTEGER NOT NULL,
    day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM " + table).fetchone()[0])
