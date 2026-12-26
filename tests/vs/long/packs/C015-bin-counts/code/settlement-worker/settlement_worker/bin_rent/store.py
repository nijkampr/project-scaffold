"""The store of the rent of the bins."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS places (hall TEXT NOT NULL, bin TEXT NOT NULL, sku TEXT NOT NULL, shop TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS rent (
    id TEXT PRIMARY KEY, shop TEXT NOT NULL, hall TEXT NOT NULL, bin TEXT NOT NULL, week TEXT NOT NULL, cents INTEGER NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
