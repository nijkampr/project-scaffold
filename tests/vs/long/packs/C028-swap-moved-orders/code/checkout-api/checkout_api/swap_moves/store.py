"""The store of the orders and their changes of address."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS areas (prefix TEXT PRIMARY KEY, zone TEXT NOT NULL, hall TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS orders (
    order_no TEXT PRIMARY KEY, day TEXT NOT NULL, ordered_door TEXT NOT NULL, ordered_zone TEXT NOT NULL,
    ordered_hall TEXT NOT NULL, door TEXT NOT NULL, zone TEXT NOT NULL, hall TEXT NOT NULL, paid_cents INTEGER NOT NULL,
    ordered_at TEXT NOT NULL, bill_door TEXT);
CREATE TABLE IF NOT EXISTS inbox (
    msg TEXT PRIMARY KEY, order_no TEXT NOT NULL, door TEXT NOT NULL, asked_at TEXT, got_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS moves (
    id TEXT PRIMARY KEY, msg TEXT NOT NULL UNIQUE, order_no TEXT NOT NULL, from_door TEXT NOT NULL, door TEXT NOT NULL,
    zone TEXT NOT NULL, hall TEXT NOT NULL, state TEXT NOT NULL, asked_at TEXT, taken_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS moves_of_an_order ON moves (order_no);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "MV-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM moves").fetchone()[0]
