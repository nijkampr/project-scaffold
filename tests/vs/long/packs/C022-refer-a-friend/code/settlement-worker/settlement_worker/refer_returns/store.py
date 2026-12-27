"""The store of refer returns."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS refunds (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, kind TEXT NOT NULL, reason TEXT NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS taken (grant_id TEXT PRIMARY KEY, refund TEXT NOT NULL REFERENCES refunds (id), day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
