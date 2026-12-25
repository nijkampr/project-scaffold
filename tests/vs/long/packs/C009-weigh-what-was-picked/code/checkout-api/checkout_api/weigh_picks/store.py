"""The store of the picking of weighed goods."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS lines (id TEXT PRIMARY KEY, order_no TEXT NOT NULL, grams INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS readings (
    msg TEXT PRIMARY KEY, line TEXT NOT NULL, order_no TEXT NOT NULL, hall TEXT NOT NULL, scale INTEGER NOT NULL,
    grams INTEGER NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS readings_of_a_line ON readings (line);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
