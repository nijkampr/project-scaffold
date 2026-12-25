"""The store of the card payments for tips."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS gifts (order_no TEXT PRIMARY KEY, cents INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS handovers (id TEXT PRIMARY KEY, order_no TEXT NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS charges (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, handover TEXT, cents INTEGER NOT NULL, state TEXT NOT NULL,
    made_on TEXT NOT NULL, collected_on TEXT);
CREATE INDEX IF NOT EXISTS charges_of_an_order ON charges (order_no);
CREATE TABLE IF NOT EXISTS refunds (
    charge TEXT PRIMARY KEY REFERENCES charges (id), cents INTEGER NOT NULL, who TEXT NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM " + table).fetchone()[0])
