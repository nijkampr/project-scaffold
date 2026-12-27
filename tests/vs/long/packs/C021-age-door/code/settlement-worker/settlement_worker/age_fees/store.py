"""The charges and what was given back of them."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS charges (
    id TEXT PRIMARY KEY, drop_id TEXT NOT NULL, order_no TEXT NOT NULL, customer TEXT NOT NULL, cents INTEGER NOT NULL,
    day TEXT NOT NULL, state TEXT NOT NULL, collected_on TEXT);
CREATE TABLE IF NOT EXISTS repayments (
    charge TEXT PRIMARY KEY REFERENCES charges (id), cents INTEGER NOT NULL, day TEXT NOT NULL, who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
