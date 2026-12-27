"""The store of fee_hall."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS taken (msg TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS messages (
    msg TEXT PRIMARY KEY, source TEXT NOT NULL, order_no TEXT NOT NULL, hall TEXT NOT NULL, kind TEXT NOT NULL,
    cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS figures (
    source TEXT NOT NULL, order_no TEXT NOT NULL, hall TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
