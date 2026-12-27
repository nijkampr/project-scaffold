"""The store of the parcels."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS parcels (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, kind TEXT NOT NULL, door TEXT NOT NULL, hall TEXT NOT NULL, day TEXT NOT NULL,
    state TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS parcels_of_an_order ON parcels (order_no);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
