"""The drops that need an ID and what was found at each."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS drops (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, customer TEXT NOT NULL, round TEXT NOT NULL, door TEXT NOT NULL,
    day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS drops_of_a_day ON drops (day, round, door);
CREATE TABLE IF NOT EXISTS checks (
    drop_id TEXT PRIMARY KEY REFERENCES drops (id), result TEXT NOT NULL, at TEXT NOT NULL, by TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
