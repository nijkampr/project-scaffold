"""The store of the deliveries of members."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS uses (
    drop_id TEXT PRIMARY KEY, order_no TEXT NOT NULL, member TEXT NOT NULL, day TEXT NOT NULL, kind TEXT NOT NULL,
    cents INTEGER NOT NULL, state TEXT NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS uses_of_a_member ON uses (member);
CREATE TABLE IF NOT EXISTS credits (
    drop_id TEXT PRIMARY KEY REFERENCES uses (drop_id), cents INTEGER NOT NULL, day TEXT NOT NULL, who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
