"""The store of the vouchers for what was taken off."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS facts (
    removal TEXT PRIMARY KEY, order_no TEXT NOT NULL, postcode TEXT NOT NULL, house TEXT NOT NULL, addition TEXT NOT NULL,
    units INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS goodwill (
    removal TEXT PRIMARY KEY REFERENCES facts (removal), order_no TEXT NOT NULL, cents INTEGER NOT NULL, state TEXT NOT NULL,
    day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
