"""The store of goods in."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS labels (code TEXT PRIMARY KEY, sku TEXT NOT NULL, units INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS receipts (
    id TEXT PRIMARY KEY, hall TEXT NOT NULL, bin TEXT NOT NULL, sku TEXT NOT NULL, pieces INTEGER NOT NULL,
    at TEXT NOT NULL, put INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS shelf (
    hall TEXT NOT NULL, bin TEXT NOT NULL, sku TEXT NOT NULL, pieces INTEGER NOT NULL, PRIMARY KEY (hall, bin, sku));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
