"""The store of the short picks."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS prices (sku TEXT PRIMARY KEY, cents INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS picks (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, sku TEXT NOT NULL, hall TEXT NOT NULL, bin TEXT NOT NULL,
    wanted INTEGER NOT NULL, picked INTEGER NOT NULL, after TEXT NOT NULL DEFAULT '', at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS refunds (
    id TEXT PRIMARY KEY, pick TEXT NOT NULL REFERENCES picks (id), order_no TEXT NOT NULL, sku TEXT NOT NULL,
    cents INTEGER NOT NULL, state TEXT NOT NULL, made_on TEXT NOT NULL, sent_on TEXT);
CREATE TABLE IF NOT EXISTS forgiven (refund TEXT PRIMARY KEY REFERENCES refunds (id), cents INTEGER NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
