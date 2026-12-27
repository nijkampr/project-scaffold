"""The accounts of the shops for refused goods, and their statements."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (order_no TEXT PRIMARY KEY, shop TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, shop TEXT NOT NULL, kind TEXT NOT NULL, ref TEXT NOT NULL, order_no TEXT NOT NULL,
    cents INTEGER NOT NULL, day TEXT NOT NULL, corrects TEXT);
CREATE INDEX IF NOT EXISTS entries_of_a_ref ON entries (ref);
CREATE INDEX IF NOT EXISTS entries_of_an_order ON entries (order_no);
CREATE TABLE IF NOT EXISTS statements (id TEXT PRIMARY KEY, shop TEXT NOT NULL, week TEXT NOT NULL, cents INTEGER NOT NULL,
    sent_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
