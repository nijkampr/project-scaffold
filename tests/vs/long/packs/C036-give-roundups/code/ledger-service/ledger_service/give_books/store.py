"""The books of the round-ups."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, shop TEXT NOT NULL, charity TEXT NOT NULL, order_no TEXT NOT NULL, kind TEXT NOT NULL,
    cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS entries_of_an_order ON entries (order_no);
CREATE TABLE IF NOT EXISTS totals (charity TEXT PRIMARY KEY, cents INTEGER NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "GE-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM entries").fetchone()[0]


def add(conn, shop, charity, order, kind, cents, day):
    ident = next_id(conn)
    conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?)", (ident, shop, charity, order, kind, cents, day))
    return ident


def total(conn):
    conn.execute("DELETE FROM totals")
    conn.execute("INSERT INTO totals SELECT charity, SUM(cents) FROM entries GROUP BY charity")
