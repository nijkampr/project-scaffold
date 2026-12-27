"""The store of the pickup points."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS ready (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, point TEXT NOT NULL, day TEXT NOT NULL, starts TEXT NOT NULL,
    ends TEXT NOT NULL, scanned TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS credits (
    id TEXT PRIMARY KEY, ready TEXT NOT NULL, order_no TEXT NOT NULL, cents INTEGER NOT NULL, state TEXT NOT NULL,
    made_on TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS credits_of_a_scan ON credits (ready);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    number = conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 1000) + 1 FROM credits").fetchone()[0]
    return "PC-%d" % number
