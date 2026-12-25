import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS lines (order_no TEXT NOT NULL, article TEXT NOT NULL, ordered INTEGER NOT NULL, sent INTEGER,
    cents INTEGER NOT NULL, PRIMARY KEY (order_no, article));
CREATE TABLE IF NOT EXISTS credits (id TEXT PRIMARY KEY, order_no TEXT NOT NULL, cents INTEGER NOT NULL,
    state TEXT NOT NULL DEFAULT 'open', day TEXT NOT NULL, sent_on TEXT);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
