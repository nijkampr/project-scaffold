"""The store of the holds: what came into the halls and what may not be picked."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS recalled (
    supplier TEXT NOT NULL, number TEXT NOT NULL, article TEXT NOT NULL, lot TEXT NOT NULL,
    PRIMARY KEY (supplier, number, lot));
CREATE TABLE IF NOT EXISTS deliveries (
    id TEXT PRIMARY KEY, hall TEXT NOT NULL, article TEXT NOT NULL, lot TEXT NOT NULL, packs INTEGER NOT NULL,
    at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS deliveries_of_a_lot ON deliveries (article, lot);
CREATE TABLE IF NOT EXISTS moves (
    seq INTEGER PRIMARY KEY, transfer TEXT NOT NULL, kind TEXT NOT NULL, from_hall TEXT NOT NULL,
    to_hall TEXT NOT NULL, article TEXT NOT NULL, lot TEXT NOT NULL, packs INTEGER NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS holds (
    hall TEXT NOT NULL, article TEXT NOT NULL, lot TEXT NOT NULL, supplier TEXT NOT NULL, number TEXT NOT NULL,
    on_at TEXT NOT NULL, since TEXT NOT NULL, PRIMARY KEY (hall, article, lot));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
