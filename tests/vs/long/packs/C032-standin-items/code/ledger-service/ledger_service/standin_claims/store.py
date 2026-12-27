"""The store of the claims on suppliers."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS shortages (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, line INTEGER NOT NULL, article TEXT NOT NULL, supplier TEXT NOT NULL,
    short INTEGER NOT NULL, cents_each INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS claims (id TEXT PRIMARY KEY, shortage TEXT NOT NULL UNIQUE REFERENCES shortages (id),
    supplier TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "CL-%d" % (conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) FROM claims").fetchone()[0] + 1)
