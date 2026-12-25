import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS packings (order_no TEXT PRIMARY KEY, box TEXT NOT NULL, hall TEXT NOT NULL, shop TEXT NOT NULL,
    round TEXT NOT NULL, day TEXT NOT NULL, packed_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS readings (id TEXT PRIMARY KEY, logger TEXT NOT NULL, box TEXT NOT NULL, order_no TEXT NOT NULL,
    temp INTEGER NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS holds (number INTEGER PRIMARY KEY, order_no TEXT NOT NULL UNIQUE, box TEXT NOT NULL,
    day TEXT NOT NULL, minutes INTEGER NOT NULL, hot_from TEXT, state TEXT NOT NULL DEFAULT 'held', made_by TEXT NOT NULL,
    released_by TEXT, released_on TEXT);
CREATE INDEX IF NOT EXISTS readings_of_order ON readings (order_no);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
