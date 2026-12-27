"""The store of the books of the bags."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS incoming (
    ref TEXT PRIMARY KEY, order_no TEXT NOT NULL, hall TEXT NOT NULL, kind TEXT NOT NULL, bags INTEGER NOT NULL,
    cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, hall TEXT NOT NULL, account TEXT NOT NULL, ref TEXT NOT NULL, order_no TEXT NOT NULL,
    cents INTEGER NOT NULL, day TEXT NOT NULL, corrects TEXT REFERENCES entries (id));
CREATE INDEX IF NOT EXISTS entries_of_a_ref ON entries (ref);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def add(conn, hall, account, ref, order_no, cents, day, corrects=None):
    ident = "BE-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM entries").fetchone()[0]
    conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (ident, hall, account, ref, order_no, cents, day,
                                                                       corrects))
    return ident
