"""The store of the debits for stand-ins."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS lines (
    pick TEXT PRIMARY KEY, order_no TEXT NOT NULL, line INTEGER NOT NULL, packs INTEGER NOT NULL, short INTEGER NOT NULL,
    cents_each INTEGER NOT NULL, sub_qty INTEGER NOT NULL, sub_cents INTEGER NOT NULL, ok INTEGER NOT NULL,
    state TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS deliveries (order_no TEXT PRIMARY KEY, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS debits (
    id TEXT PRIMARY KEY, pick TEXT NOT NULL, order_no TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL,
    state TEXT NOT NULL, sent_on TEXT);
CREATE INDEX IF NOT EXISTS debits_of_a_pick ON debits (pick);
CREATE TABLE IF NOT EXISTS paybacks (
    id TEXT PRIMARY KEY, debit TEXT NOT NULL REFERENCES debits (id), cents INTEGER NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, ?) AS INTEGER)), 0) + 1 FROM " + table, (len(prefix) + 2,)).fetchone()[0])
