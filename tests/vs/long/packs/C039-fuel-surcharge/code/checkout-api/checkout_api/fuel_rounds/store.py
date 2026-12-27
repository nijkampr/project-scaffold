"""The vans and the rounds they drove."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS vans (plate TEXT PRIMARY KEY, carrier TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS rounds (
    id TEXT PRIMARY KEY, msg TEXT NOT NULL UNIQUE, day TEXT NOT NULL, hall TEXT NOT NULL, plate TEXT NOT NULL,
    carrier TEXT NOT NULL, km INTEGER NOT NULL, at TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
