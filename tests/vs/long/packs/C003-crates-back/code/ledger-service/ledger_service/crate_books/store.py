"""The store of the crate books."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS points (point TEXT PRIMARY KEY, shop TEXT NOT NULL, place TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS incoming (
    ref TEXT PRIMARY KEY, order_no TEXT NOT NULL, point TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, shop TEXT NOT NULL, kind TEXT NOT NULL, ref TEXT NOT NULL, order_no TEXT NOT NULL,
    cents INTEGER NOT NULL, day TEXT NOT NULL, corrects TEXT REFERENCES entries (id));
CREATE INDEX IF NOT EXISTS entries_of_an_order ON entries (order_no);
CREATE INDEX IF NOT EXISTS entries_by_ref ON entries (ref);
CREATE TABLE IF NOT EXISTS statements (
    id TEXT PRIMARY KEY, shop TEXT NOT NULL, week TEXT NOT NULL, cents INTEGER NOT NULL, sent_on TEXT NOT NULL,
    UNIQUE (shop, week));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def add(conn, shop, kind, ref, order_no, cents, day, corrects=None):
    """Writes one entry and returns its id."""
    ident = "CE-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM entries").fetchone()[0]
    conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                 (ident, shop, kind, ref, order_no, cents, day, corrects))
    return ident
