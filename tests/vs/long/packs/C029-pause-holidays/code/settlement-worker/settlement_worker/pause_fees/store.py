"""The store of pause_fees."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS charges (id TEXT PRIMARY KEY, customer TEXT NOT NULL, week TEXT NOT NULL,
    cents INTEGER NOT NULL, state TEXT NOT NULL, made TEXT NOT NULL, UNIQUE (customer, week));
CREATE TABLE IF NOT EXISTS credits (charge TEXT PRIMARY KEY, cents INTEGER NOT NULL, made TEXT NOT NULL,
    who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
