"""The store of the carriers."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS carriers (prefix TEXT PRIMARY KEY, carrier TEXT NOT NULL, since TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS notices (
    id TEXT PRIMARY KEY, move TEXT NOT NULL UNIQUE, order_no TEXT NOT NULL, carrier TEXT NOT NULL, made_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "CN-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM notices").fetchone()[0]
