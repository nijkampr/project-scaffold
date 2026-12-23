"""Entries and their lines."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (entry_id TEXT PRIMARY KEY, job TEXT NOT NULL, provider_ref TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS lines (entry_id TEXT NOT NULL, account TEXT NOT NULL, amount_minor INTEGER NOT NULL);
"""


def connect(path=":memory:"):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
