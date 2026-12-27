"""The store of the bag charges."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS seen (msg TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS charges (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, customer TEXT NOT NULL, hall TEXT NOT NULL, kind TEXT NOT NULL,
    bags INTEGER NOT NULL, cents INTEGER NOT NULL, state TEXT NOT NULL, day TEXT NOT NULL, collected_on TEXT);
CREATE INDEX IF NOT EXISTS charges_of_an_order ON charges (order_no);
CREATE TABLE IF NOT EXISTS cancels (order_no TEXT PRIMARY KEY, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS repayments (
    charge TEXT PRIMARY KEY REFERENCES charges (id), cents INTEGER NOT NULL, day TEXT NOT NULL, who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "BC-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM charges").fetchone()[0]
