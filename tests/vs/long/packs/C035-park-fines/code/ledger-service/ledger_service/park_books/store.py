"""The store of the books."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS incoming (
    charge TEXT PRIMARY KEY, notice TEXT NOT NULL, account TEXT NOT NULL, cents INTEGER NOT NULL, fee INTEGER NOT NULL,
    day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS decisions (
    id TEXT PRIMARY KEY, notice TEXT NOT NULL, kind TEXT NOT NULL, cents INTEGER NOT NULL, came_on TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, account TEXT NOT NULL, kind TEXT NOT NULL, notice TEXT NOT NULL, ref TEXT NOT NULL,
    cents INTEGER NOT NULL, day TEXT NOT NULL, corrects TEXT);
CREATE INDEX IF NOT EXISTS entries_of_a_notice ON entries (notice);
CREATE TABLE IF NOT EXISTS statements (
    id TEXT PRIMARY KEY, account TEXT NOT NULL, week TEXT NOT NULL, cents INTEGER NOT NULL, sent_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def add(conn, account, kind, notice, ref, cents, day, corrects=None):
    ident = "PE-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM entries").fetchone()[0]
    conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                 (ident, account, kind, notice, ref, cents, day, corrects))
    return ident
