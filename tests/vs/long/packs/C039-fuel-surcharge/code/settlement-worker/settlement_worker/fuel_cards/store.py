"""The vans and what was filled up."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS vans (plate TEXT PRIMARY KEY, carrier TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS fills (
    id TEXT PRIMARY KEY, plate TEXT NOT NULL, carrier TEXT NOT NULL, day TEXT NOT NULL, cents INTEGER NOT NULL,
    millilitres INTEGER NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
