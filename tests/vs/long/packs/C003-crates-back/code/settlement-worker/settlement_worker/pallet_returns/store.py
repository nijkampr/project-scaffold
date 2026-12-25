"""The store of the pallet returns."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS arrivals (
    id TEXT PRIMARY KEY, number INTEGER NOT NULL, intake TEXT NOT NULL, carrier TEXT NOT NULL, pallets INTEGER NOT NULL,
    at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS credits (
    id TEXT PRIMARY KEY, arrival TEXT NOT NULL UNIQUE REFERENCES arrivals (id), carrier TEXT NOT NULL,
    cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS position (name TEXT PRIMARY KEY, value INTEGER NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
