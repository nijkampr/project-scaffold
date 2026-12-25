"""The store of what we pay the growers."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS deliveries (
    id TEXT PRIMARY KEY, hall TEXT NOT NULL, scale INTEGER NOT NULL, grower TEXT NOT NULL, price INTEGER NOT NULL,
    grams INTEGER NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS checks (
    hall TEXT NOT NULL, bench INTEGER NOT NULL, at TEXT NOT NULL, off_grams INTEGER NOT NULL,
    PRIMARY KEY (hall, bench, at));
CREATE TABLE IF NOT EXISTS payments (
    id TEXT PRIMARY KEY, delivery TEXT NOT NULL REFERENCES deliveries (id), grower TEXT NOT NULL,
    grams INTEGER NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
