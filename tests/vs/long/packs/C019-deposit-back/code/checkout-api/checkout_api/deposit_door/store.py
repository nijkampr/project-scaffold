"""The store of deposit door."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS handins (
    id TEXT PRIMARY KEY, msg TEXT NOT NULL UNIQUE, order_no TEXT NOT NULL, customer TEXT NOT NULL, kind TEXT NOT NULL,
    count INTEGER NOT NULL, state TEXT NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS handins_of_an_order ON handins (order_no);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "HI-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM handins").fetchone()[0]
