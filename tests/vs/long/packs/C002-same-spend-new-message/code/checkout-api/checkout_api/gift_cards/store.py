"""The store of the gift cards."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS cards (
    id TEXT PRIMARY KEY, balance_cents INTEGER NOT NULL, opened_on TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS moves (
    id TEXT PRIMARY KEY, card TEXT NOT NULL REFERENCES cards (id), kind TEXT NOT NULL, cents INTEGER NOT NULL,
    event TEXT, spend TEXT, order_id TEXT, till TEXT, at TEXT NOT NULL, remark TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS moves_of_a_card ON moves (card);
CREATE INDEX IF NOT EXISTS moves_by_event ON moves (event);
CREATE INDEX IF NOT EXISTS moves_by_spend ON moves (spend);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
