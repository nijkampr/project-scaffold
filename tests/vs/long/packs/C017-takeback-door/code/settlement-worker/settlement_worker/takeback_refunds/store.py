"""The store of the refunds of hand-backs."""
import sqlite3

SCHEMA = """

CREATE TABLE IF NOT EXISTS lines (
    order_no TEXT NOT NULL, sku TEXT NOT NULL, cents INTEGER NOT NULL, pieces INTEGER, delivered TEXT NOT NULL,
    PRIMARY KEY (order_no, sku));
CREATE TABLE IF NOT EXISTS handbacks (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, sku TEXT NOT NULL, qty INTEGER NOT NULL, reason TEXT NOT NULL,
    day TEXT NOT NULL, at TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'taken');
CREATE TABLE IF NOT EXISTS refunds (
    id TEXT PRIMARY KEY, handback TEXT NOT NULL UNIQUE, order_no TEXT NOT NULL, sku TEXT NOT NULL, cents INTEGER NOT NULL,
    state TEXT NOT NULL, made_on TEXT NOT NULL, sent_on TEXT);
CREATE TABLE IF NOT EXISTS write_offs (
    refund TEXT PRIMARY KEY REFERENCES refunds (id), cents INTEGER NOT NULL, day TEXT NOT NULL, who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM " + table).fetchone()[0])
