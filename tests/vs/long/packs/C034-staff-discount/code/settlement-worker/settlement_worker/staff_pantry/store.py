"""The store of the team orders."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    order_no TEXT PRIMARY KEY, shop TEXT NOT NULL, cents INTEGER NOT NULL, paid INTEGER NOT NULL,
    day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS returns (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, line INTEGER NOT NULL, cents INTEGER NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS givebacks (
    return_id TEXT PRIMARY KEY REFERENCES returns (id), order_no TEXT NOT NULL, shop TEXT NOT NULL, cents INTEGER NOT NULL,
    day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
