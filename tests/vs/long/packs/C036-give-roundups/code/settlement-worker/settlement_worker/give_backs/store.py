"""The store of the round-ups that go back."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS refunds (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, cents INTEGER NOT NULL, reason TEXT NOT NULL, day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS refunds_of_an_order ON refunds (order_no);
CREATE TABLE IF NOT EXISTS backs (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, cents INTEGER NOT NULL, state TEXT NOT NULL, made_on TEXT NOT NULL, sent_on TEXT);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "GB-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM backs").fetchone()[0]
