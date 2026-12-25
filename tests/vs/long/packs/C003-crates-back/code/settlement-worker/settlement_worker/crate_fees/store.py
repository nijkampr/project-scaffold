"""The store of the fees."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS bookings (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, state TEXT NOT NULL, instead_of TEXT, made_on TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS charges (
    id TEXT PRIMARY KEY, booking TEXT NOT NULL REFERENCES bookings (id), order_no TEXT NOT NULL, cents INTEGER NOT NULL,
    day TEXT NOT NULL, state TEXT NOT NULL, collected_on TEXT);
CREATE INDEX IF NOT EXISTS charges_of_a_booking ON charges (booking);
CREATE TABLE IF NOT EXISTS repayments (
    charge TEXT PRIMARY KEY REFERENCES charges (id), cents INTEGER NOT NULL, day TEXT NOT NULL, who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "CF-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM charges").fetchone()[0]
