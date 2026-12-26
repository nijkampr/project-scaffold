import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS readings (id TEXT PRIMARY KEY, van TEXT NOT NULL, temp INTEGER NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS flags (van TEXT NOT NULL, day TEXT NOT NULL, minutes INTEGER NOT NULL, PRIMARY KEY (van, day));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
