"""The store of the supplier accounts."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS incoming (
    ref TEXT PRIMARY KEY, order_id TEXT NOT NULL, sku TEXT NOT NULL, supplier TEXT NOT NULL, cents INTEGER NOT NULL,
    kind TEXT NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, supplier TEXT NOT NULL, ref TEXT NOT NULL, cents INTEGER NOT NULL, kind TEXT NOT NULL,
    day TEXT NOT NULL, corrects TEXT REFERENCES entries (id));
CREATE INDEX IF NOT EXISTS entries_of_a_ref ON entries (ref);
CREATE TABLE IF NOT EXISTS statements (
    id TEXT PRIMARY KEY, supplier TEXT NOT NULL, week TEXT NOT NULL, cents INTEGER NOT NULL, sent_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def add(conn, supplier, ref, cents, kind, day, corrects=None):
    ident = "JE-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM entries").fetchone()[0]
    conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?)", (ident, supplier, ref, cents, kind, day, corrects))
    return ident
