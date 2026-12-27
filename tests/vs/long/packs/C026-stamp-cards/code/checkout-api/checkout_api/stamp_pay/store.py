"""The store of the cards that go on an order."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS wants (
    id TEXT PRIMARY KEY, account TEXT NOT NULL, order_no TEXT NOT NULL, total_cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS full_cards (
    card TEXT PRIMARY KEY, account TEXT NOT NULL, full_on TEXT NOT NULL, state TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS payouts (
    id TEXT PRIMARY KEY, card TEXT NOT NULL, account TEXT NOT NULL, order_no TEXT NOT NULL, cents INTEGER NOT NULL,
    day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS rest (
    payout TEXT PRIMARY KEY REFERENCES payouts (id), account TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL,
    state TEXT NOT NULL, who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
