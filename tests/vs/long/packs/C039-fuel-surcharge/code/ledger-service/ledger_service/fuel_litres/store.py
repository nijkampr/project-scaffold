"""Fills as they came over, and the litres of each van and month."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS fills (id TEXT PRIMARY KEY, plate TEXT NOT NULL, day TEXT NOT NULL, millilitres INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS totals (plate TEXT NOT NULL, month TEXT NOT NULL, millilitres INTEGER NOT NULL, PRIMARY KEY (plate, month));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
