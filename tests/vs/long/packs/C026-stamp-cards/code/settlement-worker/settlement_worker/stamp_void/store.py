"""The store of the cancellations."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS cancels (order_no TEXT PRIMARY KEY, day TEXT NOT NULL, by_whom TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS buys (id TEXT PRIMARY KEY, order_no TEXT NOT NULL, account TEXT NOT NULL, stamps INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS buys_by_order ON buys (order_no);
CREATE TABLE IF NOT EXISTS parts (buy TEXT NOT NULL, card TEXT NOT NULL, stamps INTEGER NOT NULL, PRIMARY KEY (buy, card));
CREATE TABLE IF NOT EXISTS cards (
    id TEXT PRIMARY KEY, account TEXT NOT NULL, stamps INTEGER NOT NULL, state TEXT NOT NULL, full_on TEXT);
CREATE TABLE IF NOT EXISTS taken (
    id TEXT PRIMARY KEY, buy TEXT NOT NULL, card TEXT NOT NULL, stamps INTEGER NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_take(conn):
    return "TK-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM taken").fetchone()[0]
