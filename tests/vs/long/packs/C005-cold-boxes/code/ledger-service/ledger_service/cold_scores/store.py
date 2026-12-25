import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS scores (day TEXT NOT NULL, hall TEXT NOT NULL, readings INTEGER NOT NULL, warm INTEGER NOT NULL,
    PRIMARY KEY (day, hall));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
