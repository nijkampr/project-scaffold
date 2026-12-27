"""The store of the carrier accounts."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, carrier TEXT NOT NULL, driver TEXT NOT NULL, kind TEXT NOT NULL, ref TEXT NOT NULL,
    from_at TEXT NOT NULL, work_day TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS entries_by_ref ON entries (ref);
CREATE TABLE IF NOT EXISTS statements (
    id TEXT PRIMARY KEY, carrier TEXT NOT NULL, week TEXT NOT NULL, cents INTEGER NOT NULL, sent_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def lines(path):
    """The store of the driver pay, to read."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def add(conn, carrier, driver, kind, ref, from_at, work_day, cents, day):
    ident = "CE-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM entries").fetchone()[0]
    conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                 (ident, carrier, driver, kind, ref, from_at, work_day, cents, day))
    return ident
