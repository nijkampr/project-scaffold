"""The store of the crate counts."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS movements (
    seq INTEGER PRIMARY KEY AUTOINCREMENT, ref TEXT NOT NULL, size TEXT NOT NULL, crates INTEGER NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS counts (day TEXT NOT NULL, size TEXT NOT NULL, crates INTEGER NOT NULL, PRIMARY KEY (day, size));
CREATE TABLE IF NOT EXISTS position (name TEXT PRIMARY KEY, value INTEGER NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
