"""The store of the books."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS incoming (
    seq INTEGER PRIMARY KEY, ref TEXT NOT NULL, kind TEXT NOT NULL, account TEXT NOT NULL, cents INTEGER NOT NULL,
    day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS incoming_of_a_ref ON incoming (ref);
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, account TEXT NOT NULL, kind TEXT NOT NULL, ref TEXT NOT NULL, cents INTEGER NOT NULL,
    day TEXT NOT NULL, corrects TEXT);
CREATE INDEX IF NOT EXISTS entries_of_a_ref ON entries (ref);
CREATE TABLE IF NOT EXISTS statements (
    id TEXT PRIMARY KEY, account TEXT NOT NULL, week TEXT NOT NULL, cents INTEGER NOT NULL, sent_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    number = conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 1000) + 1 FROM entries").fetchone()[0]
    return "WE-%d" % number


def add(conn, account, kind, ref, cents, day, corrects=None):
    ident = next_id(conn)
    conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?)", (ident, account, kind, ref, cents, day, corrects))
    return ident
