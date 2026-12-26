"""The store of bill cards."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS card_inbox (
    file TEXT NOT NULL, line INTEGER NOT NULL, ref TEXT NOT NULL, invoice TEXT NOT NULL, cents INTEGER NOT NULL,
    day TEXT NOT NULL, PRIMARY KEY (file, line));
CREATE TABLE IF NOT EXISTS receipts (
    id TEXT PRIMARY KEY, file TEXT NOT NULL, line INTEGER NOT NULL, invoice TEXT NOT NULL, cents INTEGER NOT NULL,
    day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "CR-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM receipts").fetchone()[0]
