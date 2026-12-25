"""The store of lots that are near their date and go cheaper."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS stock (
    lot TEXT PRIMARY KEY, hall TEXT NOT NULL, product TEXT NOT NULL, bb TEXT NOT NULL, packs INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS marks (lot TEXT PRIMARY KEY REFERENCES stock (lot), day TEXT NOT NULL, percent INTEGER NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
