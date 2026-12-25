"""The store of the slot bookings."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS requests (
    seq INTEGER PRIMARY KEY, kind TEXT NOT NULL, request TEXT NOT NULL, order_no TEXT NOT NULL, shop TEXT, zone TEXT,
    day TEXT, hour INTEGER, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS bookings (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, shop TEXT NOT NULL, zone TEXT NOT NULL, day TEXT NOT NULL,
    hour INTEGER NOT NULL, cents INTEGER NOT NULL, state TEXT NOT NULL, request TEXT NOT NULL, made_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS bookings_of_an_order ON bookings (order_no);
CREATE INDEX IF NOT EXISTS bookings_of_a_request ON bookings (request);
CREATE TABLE IF NOT EXISTS position (name TEXT PRIMARY KEY, value INTEGER NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "SL-%d" % (conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM bookings").fetchone()[0])


def position(conn):
    row = conn.execute("SELECT value FROM position WHERE name = 'run'").fetchone()
    return row["value"] if row else 0


def move_position(conn, value):
    conn.execute("INSERT OR REPLACE INTO position VALUES ('run', ?)", (value,))
