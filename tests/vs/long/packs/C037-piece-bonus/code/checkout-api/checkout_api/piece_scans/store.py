"""The shifts, the picks and the totes of the order pickers."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS shifts (id TEXT PRIMARY KEY, picker TEXT NOT NULL, day TEXT NOT NULL, zone TEXT NOT NULL,
    at TEXT NOT NULL, UNIQUE (picker, day));
CREATE TABLE IF NOT EXISTS picks (msg TEXT PRIMARY KEY, picker TEXT NOT NULL, day TEXT NOT NULL, order_no TEXT NOT NULL,
    line INTEGER NOT NULL, pieces INTEGER NOT NULL, zone TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS totes (order_no TEXT PRIMARY KEY, picker TEXT NOT NULL, day TEXT NOT NULL, closed_at TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
