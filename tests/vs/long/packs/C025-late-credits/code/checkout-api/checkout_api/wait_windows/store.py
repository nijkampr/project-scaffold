"""The store of the windows."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
    msg TEXT PRIMARY KEY, drop_id TEXT NOT NULL, day TEXT NOT NULL, by TEXT NOT NULL, starts TEXT NOT NULL,
    ends TEXT NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS messages_of_a_drop ON messages (drop_id);
CREATE TABLE IF NOT EXISTS windows (
    drop_id TEXT PRIMARY KEY, day TEXT NOT NULL, starts TEXT NOT NULL, ends TEXT NOT NULL, msg TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
