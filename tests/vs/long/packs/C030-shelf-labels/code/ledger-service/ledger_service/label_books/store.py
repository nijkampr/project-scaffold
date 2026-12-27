"""The store of the shop accounts for price messages."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS feed (
    msg TEXT PRIMARY KEY, shop TEXT NOT NULL, sku TEXT NOT NULL, change TEXT NOT NULL, attempt INTEGER NOT NULL,
    day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, shop TEXT NOT NULL, kind TEXT NOT NULL, ref TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL,
    corrects TEXT REFERENCES entries (id));
CREATE INDEX IF NOT EXISTS entries_by_ref ON entries (ref);
CREATE TABLE IF NOT EXISTS statements (
    id TEXT PRIMARY KEY, shop TEXT NOT NULL, week TEXT NOT NULL, cents INTEGER NOT NULL, sent_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def add(conn, shop, kind, ref, cents, day, corrects=None):
    number = conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) FROM entries").fetchone()[0] + 1
    ident = "BE-%d" % number
    conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?)", (ident, shop, kind, ref, cents, day, corrects))
    return ident
