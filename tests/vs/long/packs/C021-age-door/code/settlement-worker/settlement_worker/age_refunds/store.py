"""The lines of the drops, the refunds, and what was settled beside them."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS drops (id TEXT PRIMARY KEY, order_no TEXT NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS items (
    drop_id TEXT NOT NULL REFERENCES drops (id), sku TEXT NOT NULL, aisle TEXT NOT NULL, min_age INTEGER, qty INTEGER NOT NULL,
    cents INTEGER NOT NULL, PRIMARY KEY (drop_id, sku));
CREATE TABLE IF NOT EXISTS refunds (
    id TEXT PRIMARY KEY, drop_id TEXT NOT NULL REFERENCES drops (id), order_no TEXT NOT NULL, cents INTEGER NOT NULL,
    state TEXT NOT NULL, made_on TEXT NOT NULL, sent_on TEXT);
CREATE INDEX IF NOT EXISTS refunds_of_a_drop ON refunds (drop_id);
CREATE TABLE IF NOT EXISTS recoveries (
    refund TEXT PRIMARY KEY REFERENCES refunds (id), cents INTEGER NOT NULL, day TEXT NOT NULL, who TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS till (drop_id TEXT PRIMARY KEY, cents INTEGER NOT NULL, day TEXT NOT NULL, who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
