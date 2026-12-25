"""The store of the delivery fees."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    seq INTEGER PRIMARY KEY, booking TEXT NOT NULL, order_no TEXT NOT NULL, shop TEXT NOT NULL, kind TEXT NOT NULL,
    day TEXT NOT NULL, hour INTEGER NOT NULL, cents INTEGER NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS events_of_a_booking ON events (booking);
CREATE TABLE IF NOT EXISTS slots (
    booking TEXT PRIMARY KEY, order_no TEXT NOT NULL, shop TEXT NOT NULL, day TEXT NOT NULL, hour INTEGER NOT NULL,
    cents INTEGER NOT NULL, state TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS charges (
    id TEXT PRIMARY KEY, booking TEXT NOT NULL, order_no TEXT NOT NULL, shop TEXT NOT NULL, cents INTEGER NOT NULL,
    day TEXT NOT NULL, state TEXT NOT NULL, collected_on TEXT);
CREATE INDEX IF NOT EXISTS charges_of_a_booking ON charges (booking);
CREATE TABLE IF NOT EXISTS repayments (
    charge TEXT PRIMARY KEY REFERENCES charges (id), cents INTEGER NOT NULL, day TEXT NOT NULL, who TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS position (name TEXT PRIMARY KEY, value INTEGER NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "SF-%d" % (conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM charges").fetchone()[0])


def position(conn):
    row = conn.execute("SELECT value FROM position WHERE name = 'run'").fetchone()
    return row["value"] if row else 0


def move_position(conn, value):
    conn.execute("INSERT OR REPLACE INTO position VALUES ('run', ?)", (value,))
