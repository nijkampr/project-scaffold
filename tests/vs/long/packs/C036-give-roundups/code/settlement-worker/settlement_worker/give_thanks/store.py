"""The store of the thank-you messages."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, kind TEXT NOT NULL, charity TEXT NOT NULL, cents INTEGER NOT NULL,
    day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS messages_of_an_order ON messages (order_no);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "TM-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM messages").fetchone()[0]
