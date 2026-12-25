"""The store of the tallies of the carriers."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS drops (
    drop_id TEXT PRIMARY KEY, order_no TEXT NOT NULL, carrier TEXT NOT NULL, day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS drops_of_a_day ON drops (day);
CREATE TABLE IF NOT EXISTS tallies (
    day TEXT NOT NULL, carrier TEXT NOT NULL, drops INTEGER NOT NULL, cents INTEGER NOT NULL, PRIMARY KEY (day, carrier));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
