"""The store of the shares of the shops."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS picks (
    pick TEXT PRIMARY KEY, order_no TEXT NOT NULL, line INTEGER NOT NULL, shop TEXT NOT NULL, hall TEXT NOT NULL,
    short INTEGER NOT NULL, cents_each INTEGER NOT NULL, sub_qty INTEGER NOT NULL, sub_cents INTEGER NOT NULL,
    ok INTEGER NOT NULL, state TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS deliveries (order_no TEXT PRIMARY KEY, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, shop TEXT NOT NULL, pick TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL,
    corrects TEXT REFERENCES entries (id));
CREATE INDEX IF NOT EXISTS entries_of_a_pick ON entries (pick);
CREATE TABLE IF NOT EXISTS statements (
    id TEXT PRIMARY KEY, shop TEXT NOT NULL, week TEXT NOT NULL, cents INTEGER NOT NULL, sent_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "SE-%d" % (conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) FROM entries").fetchone()[0] + 1)
