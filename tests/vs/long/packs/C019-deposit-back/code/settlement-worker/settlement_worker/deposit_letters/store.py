"""The store of deposit letters."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS payouts (
    id TEXT PRIMARY KEY, customer TEXT NOT NULL, cents INTEGER NOT NULL, state TEXT NOT NULL, paid_on TEXT);
CREATE TABLE IF NOT EXISTS letters (
    id TEXT PRIMARY KEY, customer TEXT NOT NULL, week TEXT NOT NULL, cents INTEGER NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
