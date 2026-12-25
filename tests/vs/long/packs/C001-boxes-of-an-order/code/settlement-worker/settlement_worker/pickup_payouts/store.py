"""The store of the pickup payouts."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS arrivals (
    id TEXT PRIMARY KEY, point TEXT NOT NULL, day TEXT NOT NULL, label TEXT NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS arrivals_of_a_day ON arrivals (day, point);
CREATE TABLE IF NOT EXISTS statements (
    id TEXT PRIMARY KEY, point TEXT NOT NULL, day TEXT NOT NULL, parcels INTEGER NOT NULL, amount_cents INTEGER NOT NULL,
    UNIQUE (point, day));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
