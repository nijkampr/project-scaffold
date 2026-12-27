"""The store of the returns from the lockers."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS parcels (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, wall TEXT NOT NULL, kind TEXT NOT NULL, cents INTEGER NOT NULL,
    until TEXT NOT NULL, state TEXT NOT NULL, done_at TEXT, refused_at TEXT);
CREATE INDEX IF NOT EXISTS parcels_of_an_order ON parcels (order_no);
CREATE TABLE IF NOT EXISTS returns (
    id TEXT PRIMARY KEY, parcel TEXT NOT NULL REFERENCES parcels (id), order_no TEXT NOT NULL, cents INTEGER NOT NULL,
    fee_cents INTEGER NOT NULL, day TEXT NOT NULL, state TEXT NOT NULL, sent_on TEXT);
CREATE INDEX IF NOT EXISTS returns_of_a_parcel ON returns (parcel);
CREATE TABLE IF NOT EXISTS repayments (
    ret TEXT PRIMARY KEY REFERENCES returns (id), cents INTEGER NOT NULL, day TEXT NOT NULL, who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "RT-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM returns").fetchone()[0]
