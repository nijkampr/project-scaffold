import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS scans (id TEXT PRIMARY KEY, box TEXT NOT NULL, kind TEXT NOT NULL, order_no TEXT, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS missing (box TEXT NOT NULL, day TEXT NOT NULL, order_no TEXT, PRIMARY KEY (box, day));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
