"""The store of the checkout lanes."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS changes (
    id TEXT PRIMARY KEY, sku TEXT NOT NULL, name TEXT NOT NULL, per TEXT NOT NULL, cents INTEGER NOT NULL,
    multi INTEGER NOT NULL DEFAULT 1, multi_cents INTEGER, starts TEXT NOT NULL, entered TEXT NOT NULL, state TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS changes_of_goods ON changes (sku, starts);
CREATE TABLE IF NOT EXISTS lines (
    id TEXT PRIMARY KEY, sale TEXT NOT NULL, shop TEXT NOT NULL, sku TEXT NOT NULL, qty INTEGER NOT NULL,
    cents INTEGER NOT NULL, payer TEXT NOT NULL, at TEXT NOT NULL, repaid INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS lines_of_a_sale ON lines (sale);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "TL-%d" % (conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) FROM lines").fetchone()[0] + 1)
