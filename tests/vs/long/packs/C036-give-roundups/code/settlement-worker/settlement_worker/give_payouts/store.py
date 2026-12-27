"""The store of the payouts to the charities."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS payouts (
    id TEXT PRIMARY KEY, month TEXT NOT NULL, charity TEXT NOT NULL, cents INTEGER NOT NULL, state TEXT NOT NULL,
    made_on TEXT NOT NULL, sent_on TEXT);
CREATE TABLE IF NOT EXISTS lines (
    payout TEXT NOT NULL REFERENCES payouts (id), order_no TEXT NOT NULL, cents INTEGER NOT NULL, PRIMARY KEY (payout, order_no));
CREATE TABLE IF NOT EXISTS adjustments (
    id TEXT PRIMARY KEY, month TEXT NOT NULL, charity TEXT NOT NULL, order_no TEXT NOT NULL, cents INTEGER NOT NULL,
    day TEXT NOT NULL, payout TEXT REFERENCES payouts (id));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM " + table).fetchone()[0])
