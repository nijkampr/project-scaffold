"""The books of the delivery fees."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS feed (
    seq INTEGER PRIMARY KEY, kind TEXT NOT NULL, ref TEXT NOT NULL, booking TEXT NOT NULL, shop TEXT NOT NULL,
    cents INTEGER NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, shop TEXT NOT NULL, kind TEXT NOT NULL, ref TEXT NOT NULL, booking TEXT NOT NULL,
    cents INTEGER NOT NULL, day TEXT NOT NULL, corrects TEXT REFERENCES entries (id));
CREATE INDEX IF NOT EXISTS entries_of_a_booking ON entries (booking);
CREATE TABLE IF NOT EXISTS statements (
    id TEXT PRIMARY KEY, shop TEXT NOT NULL, week TEXT NOT NULL, cents INTEGER NOT NULL, sent_on TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS position (name TEXT PRIMARY KEY, value INTEGER NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_number(conn):
    return conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM entries").fetchone()[0]


def add(conn, number, shop, kind, ref, booking, cents, day, corrects=None):
    ident = "SE-%d" % number
    conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                 (ident, shop, kind, ref, booking, cents, day, corrects))
    return ident


def position(conn):
    row = conn.execute("SELECT value FROM position WHERE name = 'run'").fetchone()
    return row["value"] if row else 0


def move_position(conn, value):
    conn.execute("INSERT OR REPLACE INTO position VALUES ('run', ?)", (value,))
