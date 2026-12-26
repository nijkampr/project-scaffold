"""The store of bill books."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS incoming (
    invoice TEXT PRIMARY KEY, account TEXT NOT NULL, cents INTEGER NOT NULL, issued_on TEXT NOT NULL,
    booked INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, account TEXT NOT NULL, month TEXT NOT NULL, ref TEXT NOT NULL, cents INTEGER NOT NULL,
    day TEXT NOT NULL, corrects TEXT);
CREATE INDEX IF NOT EXISTS entries_of_an_account ON entries (account, month);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "BE-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM entries").fetchone()[0]
