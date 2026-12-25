"""The store of the bin counts."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS labels (code TEXT PRIMARY KEY, sku TEXT NOT NULL, units INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS stock (
    hall TEXT NOT NULL, bin TEXT NOT NULL, sku TEXT NOT NULL, free INTEGER NOT NULL, PRIMARY KEY (hall, bin, sku));
CREATE TABLE IF NOT EXISTS holds (
    order_no TEXT NOT NULL, hall TEXT NOT NULL, bin TEXT NOT NULL, sku TEXT NOT NULL, qty INTEGER NOT NULL,
    placed_at TEXT NOT NULL, picked_at TEXT NOT NULL DEFAULT '', cancelled_at TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS holds_of_a_bin ON holds (hall, bin, sku);
CREATE TABLE IF NOT EXISTS counts (
    line TEXT PRIMARY KEY, round TEXT NOT NULL, hall TEXT NOT NULL, bin TEXT NOT NULL, sku TEXT NOT NULL,
    qty INTEGER NOT NULL, book INTEGER, diff INTEGER, at TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
