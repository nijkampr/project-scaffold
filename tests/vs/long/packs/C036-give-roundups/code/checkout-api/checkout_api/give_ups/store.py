"""The store of the round-ups."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS months (first_day TEXT PRIMARY KEY, last_day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS turns (from_at TEXT PRIMARY KEY, charity TEXT NOT NULL, why TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS gifts (
    order_no TEXT PRIMARY KEY, shop TEXT NOT NULL, charity TEXT NOT NULL, step INTEGER NOT NULL, total_cents INTEGER NOT NULL,
    door_cents INTEGER, cents INTEGER NOT NULL, state TEXT NOT NULL, placed_at TEXT NOT NULL, deliver_on TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS gifts_of_a_day ON gifts (deliver_on);
CREATE INDEX IF NOT EXISTS gifts_placed ON gifts (placed_at);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
