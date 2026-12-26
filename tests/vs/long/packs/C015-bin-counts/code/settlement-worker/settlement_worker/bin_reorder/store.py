"""The store of the orders to suppliers."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS shelf (
    hall TEXT NOT NULL, bin TEXT NOT NULL, sku TEXT NOT NULL, low INTEGER NOT NULL, full INTEGER NOT NULL,
    PRIMARY KEY (hall, bin, sku));
CREATE TABLE IF NOT EXISTS lows (
    line TEXT PRIMARY KEY, hall TEXT NOT NULL, bin TEXT NOT NULL, sku TEXT NOT NULL, free INTEGER NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS proposals (
    id TEXT PRIMARY KEY, line TEXT NOT NULL, hall TEXT NOT NULL, bin TEXT NOT NULL, sku TEXT NOT NULL,
    pieces INTEGER NOT NULL, state TEXT NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS cancels (proposal TEXT PRIMARY KEY REFERENCES proposals (id), pieces INTEGER NOT NULL,
    day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
