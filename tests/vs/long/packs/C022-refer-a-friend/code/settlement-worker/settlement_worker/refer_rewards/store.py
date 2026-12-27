"""The store of refer rewards."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    order_no TEXT PRIMARY KEY, account TEXT NOT NULL, depot TEXT NOT NULL, cents INTEGER NOT NULL, placed_at TEXT NOT NULL,
    state TEXT NOT NULL, delivered_at TEXT, seq INTEGER);
CREATE INDEX IF NOT EXISTS orders_of_an_account ON orders (account);
CREATE TABLE IF NOT EXISTS grants (
    id TEXT PRIMARY KEY, invite TEXT NOT NULL, account TEXT NOT NULL, side TEXT NOT NULL, cents INTEGER NOT NULL,
    order_no TEXT NOT NULL REFERENCES orders (order_no), day TEXT NOT NULL, state TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS notices (grant_id TEXT PRIMARY KEY, account TEXT NOT NULL, day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS grants_of_an_invite ON grants (invite);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
