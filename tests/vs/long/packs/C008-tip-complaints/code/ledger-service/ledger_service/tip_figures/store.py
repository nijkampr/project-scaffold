"""The store of the figures."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS arrivals (
    seq INTEGER PRIMARY KEY, order_no TEXT NOT NULL, carrier TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS counts (day TEXT NOT NULL, handovers INTEGER NOT NULL, PRIMARY KEY (day));
CREATE TABLE IF NOT EXISTS position (name TEXT PRIMARY KEY, value INTEGER NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
