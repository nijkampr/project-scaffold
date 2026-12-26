"""The store of the discounts paid with points."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS spends (
    id TEXT PRIMARY KEY, req TEXT NOT NULL, account TEXT NOT NULL, cart TEXT NOT NULL, points INTEGER NOT NULL,
    day TEXT NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS spends_of_a_request ON spends (req);
CREATE TABLE IF NOT EXISTS givebacks (
    spend TEXT PRIMARY KEY REFERENCES spends (id), points INTEGER NOT NULL, day TEXT NOT NULL, who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM " + table).fetchone()[0])
