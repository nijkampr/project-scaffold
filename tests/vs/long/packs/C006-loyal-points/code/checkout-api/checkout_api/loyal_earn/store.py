"""The store of the points that were given."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS deliveries (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, part INTEGER NOT NULL, account TEXT NOT NULL, shop TEXT NOT NULL,
    cents INTEGER NOT NULL, pointed_cents INTEGER NOT NULL, day TEXT NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS deliveries_of_an_order ON deliveries (order_no);
CREATE TABLE IF NOT EXISTS grants (
    id TEXT PRIMARY KEY, delivery TEXT NOT NULL, order_no TEXT NOT NULL, account TEXT NOT NULL, points INTEGER NOT NULL,
    base INTEGER NOT NULL, day TEXT NOT NULL, who TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS grants_of_an_order ON grants (order_no);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM " + table).fetchone()[0])
