"""The store of the tally."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS pieces (
    seq INTEGER PRIMARY KEY, report TEXT NOT NULL, carrier TEXT NOT NULL, pieces INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tallies (carrier TEXT PRIMARY KEY, pieces INTEGER NOT NULL, since TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS position (name TEXT PRIMARY KEY, value INTEGER NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
