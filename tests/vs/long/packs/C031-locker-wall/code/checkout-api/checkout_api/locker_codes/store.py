"""The store of the locker codes."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS walls (wall TEXT PRIMARY KEY, supplier TEXT NOT NULL, place TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS parcels (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, shop TEXT NOT NULL, wall TEXT NOT NULL REFERENCES walls (wall),
    box INTEGER NOT NULL, kind TEXT NOT NULL, cents INTEGER NOT NULL, put_at TEXT NOT NULL, until TEXT NOT NULL,
    state TEXT NOT NULL, done_at TEXT);
CREATE INDEX IF NOT EXISTS parcels_of_an_order ON parcels (order_no);
CREATE TABLE IF NOT EXISTS opens (msg TEXT PRIMARY KEY, order_no TEXT NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS opens_of_an_order ON opens (order_no);
CREATE TABLE IF NOT EXISTS knocks (
    msg TEXT PRIMARY KEY, order_no TEXT NOT NULL, wall TEXT NOT NULL, at TEXT NOT NULL, reason TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS pushes (
    id TEXT PRIMARY KEY, parcel TEXT NOT NULL REFERENCES parcels (id), wall TEXT NOT NULL, until TEXT NOT NULL,
    sent_at TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
