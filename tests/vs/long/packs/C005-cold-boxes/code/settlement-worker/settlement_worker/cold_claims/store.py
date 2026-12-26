import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS legs (order_no TEXT NOT NULL, leg INTEGER NOT NULL, carrier TEXT NOT NULL, picked_up TEXT,
    handed_over TEXT, PRIMARY KEY (order_no, leg));
CREATE TABLE IF NOT EXISTS goods (order_no TEXT PRIMARY KEY, cents INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS claims (id TEXT PRIMARY KEY, order_no TEXT NOT NULL, carrier TEXT NOT NULL, cents INTEGER NOT NULL,
    kind TEXT NOT NULL DEFAULT 'claim', state TEXT NOT NULL DEFAULT 'open', day TEXT NOT NULL, sent_on TEXT);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
