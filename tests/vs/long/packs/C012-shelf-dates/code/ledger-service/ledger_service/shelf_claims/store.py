"""The store of claims on suppliers for goods that came in too near their date."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS arrivals (
    arrival TEXT PRIMARY KEY, note TEXT NOT NULL, supplier TEXT NOT NULL, product TEXT NOT NULL, packs INTEGER NOT NULL,
    cents_each INTEGER NOT NULL, bb TEXT NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS claims (
    id TEXT PRIMARY KEY, arrival TEXT NOT NULL, note TEXT NOT NULL, supplier TEXT NOT NULL, cents INTEGER NOT NULL,
    day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS claims_of_a_note ON claims (note);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "SL-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM claims").fetchone()[0]
