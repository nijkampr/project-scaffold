"""The store of deposit payouts."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS handins (
    id TEXT PRIMARY KEY, msg TEXT NOT NULL UNIQUE, order_no TEXT NOT NULL, customer TEXT NOT NULL, kind TEXT NOT NULL,
    count INTEGER NOT NULL, state TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS orders (order_no TEXT PRIMARY KEY, customer TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS customers (customer TEXT PRIMARY KEY, instant INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS payouts (
    id TEXT PRIMARY KEY, handin_id TEXT NOT NULL REFERENCES handins (id), customer TEXT NOT NULL, cents INTEGER NOT NULL,
    state TEXT NOT NULL, made_on TEXT NOT NULL, paid_on TEXT);
CREATE INDEX IF NOT EXISTS payouts_of_a_handin ON payouts (handin_id);
CREATE TABLE IF NOT EXISTS write_offs (payout TEXT PRIMARY KEY REFERENCES payouts (id), cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS by_hand (
    handin_id TEXT PRIMARY KEY REFERENCES handins (id), cents INTEGER NOT NULL, who TEXT NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "PO-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM payouts").fetchone()[0]
