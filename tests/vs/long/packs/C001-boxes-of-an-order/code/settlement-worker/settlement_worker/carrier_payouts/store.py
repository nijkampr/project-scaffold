"""The store of the carrier payouts."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS scans (
    id TEXT PRIMARY KEY, depot TEXT NOT NULL, day TEXT NOT NULL, tour TEXT NOT NULL, code TEXT NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS scans_of_a_day ON scans (depot, day);
CREATE TABLE IF NOT EXISTS payouts (
    id TEXT PRIMARY KEY, depot TEXT NOT NULL, day TEXT NOT NULL, parcels INTEGER NOT NULL, rate_cents INTEGER NOT NULL,
    amount_cents INTEGER NOT NULL, state TEXT NOT NULL, sent_on TEXT, UNIQUE (depot, day));
CREATE TABLE IF NOT EXISTS corrections (
    id TEXT PRIMARY KEY, payout TEXT NOT NULL REFERENCES payouts (id), parcels INTEGER NOT NULL,
    amount_cents INTEGER NOT NULL, reason TEXT NOT NULL, sent_on TEXT);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
