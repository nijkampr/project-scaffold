"""The statements and the lines they are made of."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS statements (id TEXT PRIMARY KEY, agency TEXT NOT NULL, week TEXT NOT NULL, cents INTEGER NOT NULL,
    made_on TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS stated (statement TEXT NOT NULL, line TEXT NOT NULL, picker TEXT NOT NULL, day TEXT NOT NULL,
    cents INTEGER NOT NULL, PRIMARY KEY (statement, line));
CREATE TABLE IF NOT EXISTS supplements (id TEXT PRIMARY KEY, agency TEXT NOT NULL, week TEXT NOT NULL, cents INTEGER NOT NULL,
    made_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
