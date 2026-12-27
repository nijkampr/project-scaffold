"""The store of deposit charges."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (sku TEXT PRIMARY KEY, kind TEXT NOT NULL, containers INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS drops (
    report TEXT PRIMARY KEY, order_no TEXT NOT NULL, drop_no INTEGER NOT NULL, customer TEXT NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS drops_of_an_order ON drops (order_no);
CREATE TABLE IF NOT EXISTS drop_lines (report TEXT NOT NULL REFERENCES drops (report), sku TEXT NOT NULL, qty INTEGER NOT NULL,
    PRIMARY KEY (report, sku));
CREATE TABLE IF NOT EXISTS charges (
    id TEXT PRIMARY KEY, report TEXT NOT NULL REFERENCES drops (report), order_no TEXT NOT NULL, drop_no INTEGER NOT NULL,
    customer TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS charges_of_an_order ON charges (order_no);
CREATE TABLE IF NOT EXISTS waived (order_no TEXT NOT NULL, drop_no INTEGER NOT NULL, who TEXT NOT NULL, day TEXT NOT NULL,
    PRIMARY KEY (order_no, drop_no));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "DC-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM charges").fetchone()[0]
