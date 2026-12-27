"""The mistakes found at the door, with what the handhelds said about the orders."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS picks (order_no TEXT NOT NULL, line INTEGER NOT NULL, picker TEXT NOT NULL, day TEXT NOT NULL,
    pieces INTEGER NOT NULL, PRIMARY KEY (order_no, line));
CREATE TABLE IF NOT EXISTS totes (order_no TEXT PRIMARY KEY, picker TEXT NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS errors (id TEXT PRIMARY KEY, order_no TEXT NOT NULL, line INTEGER NOT NULL, kind TEXT NOT NULL,
    pieces INTEGER NOT NULL, day TEXT NOT NULL, picker TEXT NOT NULL, reported_at TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
