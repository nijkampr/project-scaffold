"""The shifts and cases of the fillers, and what they earned."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS shifts (filler TEXT NOT NULL, day TEXT NOT NULL, zone TEXT NOT NULL, PRIMARY KEY (filler, day));
CREATE TABLE IF NOT EXISTS cases (id TEXT PRIMARY KEY, filler TEXT NOT NULL, day TEXT NOT NULL, cases INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS pay (filler TEXT NOT NULL, day TEXT NOT NULL, zone TEXT NOT NULL, cases INTEGER NOT NULL,
    cents INTEGER NOT NULL, PRIMARY KEY (filler, day));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
