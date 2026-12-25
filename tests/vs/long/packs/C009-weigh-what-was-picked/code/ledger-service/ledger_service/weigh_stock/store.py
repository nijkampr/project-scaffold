"""The store of the kilos that left the halls."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS movements (
    seq INTEGER PRIMARY KEY, ref TEXT NOT NULL, hall TEXT NOT NULL, grams INTEGER NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS movements_of_a_ref ON movements (ref);
CREATE TABLE IF NOT EXISTS counts (day TEXT NOT NULL, hall TEXT NOT NULL, grams INTEGER NOT NULL, PRIMARY KEY (day, hall));
CREATE TABLE IF NOT EXISTS position (name TEXT PRIMARY KEY, value INTEGER NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
