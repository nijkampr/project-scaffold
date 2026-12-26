"""The store of the refusals at the door."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS refusals (
    msg TEXT PRIMARY KEY, device TEXT NOT NULL, tap INTEGER NOT NULL, order_no TEXT NOT NULL, line INTEGER NOT NULL,
    packs INTEGER NOT NULL, at TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'taken');
CREATE INDEX IF NOT EXISTS refusals_of_a_line ON refusals (order_no, line);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
