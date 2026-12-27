"""The pickups that need an ID and what the staff found."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS pickups (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, point TEXT NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS checks (
    pickup_id TEXT PRIMARY KEY REFERENCES pickups (id), result TEXT NOT NULL, at TEXT NOT NULL, by TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
