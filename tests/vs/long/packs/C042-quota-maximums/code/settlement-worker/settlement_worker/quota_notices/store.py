"""The store of the notices."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS facts (
    removal TEXT PRIMARY KEY, order_no TEXT NOT NULL, name TEXT NOT NULL, units INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS notices (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, kind TEXT NOT NULL, ref TEXT, state TEXT NOT NULL, day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS notices_of_an_order ON notices (order_no, kind);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "QN-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM notices").fetchone()[0]
