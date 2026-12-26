"""The store of bill rebates."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS deliveries (line TEXT PRIMARY KEY, account TEXT NOT NULL, cents INTEGER NOT NULL,
    delivered_on TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS rebates (account TEXT NOT NULL, month TEXT NOT NULL, turnover INTEGER NOT NULL,
    cents INTEGER NOT NULL, PRIMARY KEY (account, month));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
