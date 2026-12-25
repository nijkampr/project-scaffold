"""The store of what was handed to drivers."""
import sqlite3

SCHEMA = """

CREATE TABLE IF NOT EXISTS handbacks (
    id TEXT PRIMARY KEY, msg TEXT NOT NULL UNIQUE, order_no TEXT NOT NULL, visit_no TEXT NOT NULL, sku TEXT NOT NULL,
    qty INTEGER NOT NULL, reason TEXT NOT NULL, carrier TEXT NOT NULL, day TEXT NOT NULL, at TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'taken');
CREATE INDEX IF NOT EXISTS handbacks_of_a_day ON handbacks (day);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM " + table).fetchone()[0])
