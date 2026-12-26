"""The store of the refunds of plans."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS ends (
    member TEXT PRIMARY KEY, charge TEXT NOT NULL, cents INTEGER NOT NULL, from_day TEXT NOT NULL, days INTEGER,
    ended_on TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS refunds (
    id TEXT PRIMARY KEY, member TEXT NOT NULL, charge TEXT NOT NULL, cents INTEGER NOT NULL, state TEXT NOT NULL,
    made_on TEXT NOT NULL, sent_on TEXT);
CREATE TABLE IF NOT EXISTS takebacks (
    refund TEXT PRIMARY KEY REFERENCES refunds (id), cents INTEGER NOT NULL, day TEXT NOT NULL, who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    row = conn.execute("SELECT MAX(CAST(substr(id, 4) AS INTEGER)) FROM refunds").fetchone()
    return "PF-%d" % ((row[0] or 30000) + 1)
