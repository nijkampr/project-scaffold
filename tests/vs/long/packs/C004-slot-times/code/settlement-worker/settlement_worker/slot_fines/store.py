"""The store of the fines of the carriers."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS rounds (
    booking TEXT PRIMARY KEY, carrier TEXT NOT NULL, day TEXT NOT NULL, hour INTEGER NOT NULL);

CREATE TABLE IF NOT EXISTS inbox (
    seq INTEGER PRIMARY KEY, msg TEXT NOT NULL, booking TEXT NOT NULL, visit INTEGER NOT NULL, arrived TEXT NOT NULL,
    at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS arrivals (booking TEXT PRIMARY KEY, arrived TEXT NOT NULL, msg TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS fines (
    booking TEXT PRIMARY KEY, carrier TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
