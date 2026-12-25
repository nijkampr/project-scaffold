"""The store of the loads of the vans."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS scans (
    seq INTEGER PRIMARY KEY, booking TEXT NOT NULL, hall TEXT NOT NULL, day TEXT NOT NULL, bags INTEGER NOT NULL,
    at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS loads (hall TEXT NOT NULL, day TEXT NOT NULL, deliveries INTEGER NOT NULL,
    PRIMARY KEY (hall, day));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
