"""The store of the torn bags."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS reports (
    msg TEXT PRIMARY KEY, device TEXT NOT NULL, order_no TEXT NOT NULL, day TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS goodwill (id TEXT PRIMARY KEY, msg TEXT NOT NULL REFERENCES reports (msg), cents INTEGER NOT NULL,
    day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "GW-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM goodwill").fetchone()[0]
