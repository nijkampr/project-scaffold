"""The store of what was handed over at the door."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS handovers (
    msg TEXT NOT NULL, order_no TEXT NOT NULL, article TEXT NOT NULL, units INTEGER NOT NULL, day TEXT NOT NULL,
    PRIMARY KEY (msg, article));
CREATE INDEX IF NOT EXISTS handovers_of_an_order ON handovers (order_no);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
