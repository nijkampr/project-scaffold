"""The store of deal_tallies."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS moves (
    seq INTEGER PRIMARY KEY, deal TEXT NOT NULL, order_no TEXT NOT NULL, units INTEGER NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tallies (day TEXT NOT NULL, deal TEXT NOT NULL, units INTEGER NOT NULL, PRIMARY KEY (day, deal));
CREATE TABLE IF NOT EXISTS position (name TEXT PRIMARY KEY, value INTEGER NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
