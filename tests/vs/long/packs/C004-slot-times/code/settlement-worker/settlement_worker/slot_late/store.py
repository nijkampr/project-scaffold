"""The store of the fees that go back."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS slots (
    booking TEXT PRIMARY KEY, order_no TEXT NOT NULL, shop TEXT NOT NULL, day TEXT NOT NULL, hour INTEGER NOT NULL,
    cents INTEGER NOT NULL);

CREATE TABLE IF NOT EXISTS inbox (
    seq INTEGER PRIMARY KEY, msg TEXT NOT NULL, booking TEXT NOT NULL, visit INTEGER NOT NULL, arrived TEXT NOT NULL,
    at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS arrivals (booking TEXT PRIMARY KEY, arrived TEXT NOT NULL, msg TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS credits (
    id TEXT PRIMARY KEY, booking TEXT NOT NULL, order_no TEXT NOT NULL, shop TEXT NOT NULL, cents INTEGER NOT NULL,
    state TEXT NOT NULL, made_on TEXT NOT NULL, sent_on TEXT, who TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS credits_of_a_booking ON credits (booking);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "SC-%d" % (conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM credits").fetchone()[0])
