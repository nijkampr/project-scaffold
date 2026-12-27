"""The store of the refunds: what went back, and what was taken back again."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS refunds (
    id TEXT PRIMARY KEY, line TEXT NOT NULL, order_no TEXT NOT NULL, shop TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('refund', 'reversal')), percent INTEGER NOT NULL, cents INTEGER NOT NULL,
    vat INTEGER NOT NULL, day TEXT NOT NULL, of_refund TEXT REFERENCES refunds (id));
CREATE INDEX IF NOT EXISTS refunds_of_a_line ON refunds (line);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM " + table).fetchone()[0])
