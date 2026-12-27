"""The store of the books."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, hall TEXT NOT NULL, order_no TEXT NOT NULL, ref TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS entries_of_a_ref ON entries (ref);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def add(conn, hall, order_no, ref, cents, day):
    ident = "SE-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM entries").fetchone()[0]
    conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?)", (ident, hall, order_no, ref, cents, day))
    return ident
