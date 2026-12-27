"""The store of the storage fees."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS puts (id TEXT PRIMARY KEY, parcel TEXT NOT NULL, wall TEXT NOT NULL, box INTEGER NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS puts_of_a_parcel ON puts (parcel);
CREATE TABLE IF NOT EXISTS parcels (id TEXT PRIMARY KEY, order_no TEXT NOT NULL, state TEXT NOT NULL, done_at TEXT);
CREATE TABLE IF NOT EXISTS fees (
    id TEXT PRIMARY KEY, parcel TEXT NOT NULL REFERENCES parcels (id), cents INTEGER NOT NULL, days INTEGER NOT NULL,
    day TEXT NOT NULL, state TEXT NOT NULL, collected_on TEXT);
CREATE INDEX IF NOT EXISTS fees_of_a_parcel ON fees (parcel);
CREATE TABLE IF NOT EXISTS repayments (
    fee TEXT PRIMARY KEY REFERENCES fees (id), cents INTEGER NOT NULL, day TEXT NOT NULL, who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "SF-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM fees").fetchone()[0]
