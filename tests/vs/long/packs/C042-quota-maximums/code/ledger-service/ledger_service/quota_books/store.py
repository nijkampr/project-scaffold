"""The store of the books."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS incoming (
    ref TEXT PRIMARY KEY, order_no TEXT NOT NULL, shop TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL,
    source TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, shop TEXT NOT NULL, kind TEXT NOT NULL, ref TEXT NOT NULL, order_no TEXT NOT NULL,
    cents INTEGER NOT NULL, day TEXT NOT NULL, corrects TEXT REFERENCES entries (id));
CREATE INDEX IF NOT EXISTS entries_of_a_ref ON entries (ref);
CREATE TABLE IF NOT EXISTS statements (
    shop TEXT NOT NULL, week TEXT NOT NULL, cents INTEGER NOT NULL, sent_on TEXT NOT NULL, PRIMARY KEY (shop, week));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "QE-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM entries").fetchone()[0]


def add(conn, shop, kind, ref, order_no, cents, day, corrects=None):
    ident = next_id(conn)
    conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (ident, shop, kind, ref, order_no, cents, day, corrects))
    return ident
