"""The store of what the halls pay for near dates."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, hall TEXT NOT NULL, kind TEXT NOT NULL, ref TEXT NOT NULL, order_no TEXT NOT NULL,
    cents INTEGER NOT NULL, day TEXT NOT NULL, corrects TEXT REFERENCES entries (id));
CREATE INDEX IF NOT EXISTS entries_of_an_order ON entries (order_no);
CREATE INDEX IF NOT EXISTS entries_by_ref ON entries (ref);
CREATE TABLE IF NOT EXISTS statements (
    id TEXT PRIMARY KEY, hall TEXT NOT NULL, week TEXT NOT NULL, cents INTEGER NOT NULL, sent_on TEXT NOT NULL,
    UNIQUE (hall, week));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "HE-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM entries").fetchone()[0]
