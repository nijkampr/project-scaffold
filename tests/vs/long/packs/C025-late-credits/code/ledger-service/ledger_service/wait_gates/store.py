"""The store of the room at the gates."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS inbox (
    seq INTEGER PRIMARY KEY, msg TEXT NOT NULL, route TEXT NOT NULL, hall TEXT NOT NULL, day TEXT NOT NULL,
    kind TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS room (
    hall TEXT NOT NULL, day TEXT NOT NULL, vans INTEGER NOT NULL, minutes INTEGER NOT NULL, PRIMARY KEY (hall, day));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
