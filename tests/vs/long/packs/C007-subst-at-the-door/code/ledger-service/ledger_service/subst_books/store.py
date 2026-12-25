"""The store of the shortage accounts of the suppliers."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS shortages (
    pick TEXT PRIMARY KEY, order_no TEXT NOT NULL, hall TEXT NOT NULL, supplier TEXT NOT NULL, article TEXT NOT NULL,
    packs INTEGER NOT NULL, picked_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, supplier TEXT NOT NULL, pick TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS entries_of_a_pick ON entries (pick);
CREATE TABLE IF NOT EXISTS statements (
    id TEXT PRIMARY KEY, supplier TEXT NOT NULL, week TEXT NOT NULL, cents INTEGER NOT NULL, sent_on TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS waived (
    pick TEXT PRIMARY KEY, who TEXT NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "SB-%d" % (conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) FROM entries").fetchone()[0] + 1)
