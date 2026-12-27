"""The store of the shelf counts."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS moves (
    msg TEXT PRIMARY KEY, device TEXT NOT NULL, scan INTEGER NOT NULL, hall TEXT NOT NULL, kind TEXT NOT NULL,
    bags INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS stock (day TEXT NOT NULL, hall TEXT NOT NULL, kind TEXT NOT NULL, bags INTEGER NOT NULL,
    PRIMARY KEY (day, hall, kind));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
