"""What was paid by card and what of it did not come."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    order_no TEXT PRIMARY KEY, card_cents INTEGER NOT NULL, delivered_on TEXT, state TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS seen (msg TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS shorts (
    order_no TEXT NOT NULL, line INTEGER NOT NULL, cents INTEGER NOT NULL, PRIMARY KEY (order_no, line));
CREATE TABLE IF NOT EXISTS givebacks (id TEXT PRIMARY KEY, order_no TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS givebacks_of_an_order ON givebacks (order_no);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "GB-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM givebacks").fetchone()[0]
