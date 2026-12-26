"""The store of the stock moves."""
import sqlite3

SCHEMA = """

CREATE TABLE IF NOT EXISTS reasons (
    handback TEXT PRIMARY KEY, order_no TEXT NOT NULL, sku TEXT NOT NULL, qty INTEGER NOT NULL, reason TEXT NOT NULL,
    day TEXT NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS reasons_of_a_thing ON reasons (order_no, sku);
CREATE TABLE IF NOT EXISTS scans (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, sku TEXT NOT NULL, qty INTEGER NOT NULL, day TEXT NOT NULL,
    at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS moves (
    id TEXT PRIMARY KEY, scan TEXT NOT NULL REFERENCES scans (id), sku TEXT NOT NULL, kind TEXT NOT NULL,
    qty INTEGER NOT NULL, day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS moves_of_a_scan ON moves (scan);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM " + table).fetchone()[0])
