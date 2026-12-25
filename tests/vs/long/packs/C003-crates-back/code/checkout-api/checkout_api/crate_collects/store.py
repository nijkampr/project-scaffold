"""The store of the collections."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS bookings (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, door TEXT NOT NULL, route TEXT NOT NULL, day TEXT NOT NULL,
    crates INTEGER NOT NULL, state TEXT NOT NULL, instead_of TEXT REFERENCES bookings (id), made_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS bookings_of_a_day ON bookings (day, route);
CREATE TABLE IF NOT EXISTS stops (
    msg TEXT PRIMARY KEY, route TEXT NOT NULL, day TEXT NOT NULL, seq INTEGER NOT NULL,
    booking TEXT NOT NULL REFERENCES bookings (id), result TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS vouchers (
    id TEXT PRIMARY KEY, booking TEXT NOT NULL REFERENCES bookings (id), cents INTEGER NOT NULL, state TEXT NOT NULL,
    day TEXT NOT NULL, who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM " + table).fetchone()[0])
