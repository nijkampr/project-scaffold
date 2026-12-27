"""The store of the pay reports."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
    id TEXT PRIMARY KEY, ref TEXT NOT NULL, part INTEGER NOT NULL, kind TEXT NOT NULL, staff TEXT NOT NULL,
    for_period TEXT NOT NULL, in_period TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS items_of_a_ref ON items (ref, part);
CREATE TABLE IF NOT EXISTS reports (
    period TEXT NOT NULL, staff TEXT NOT NULL, cents INTEGER NOT NULL, made_on TEXT NOT NULL, PRIMARY KEY (period, staff));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "PI-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM items").fetchone()[0]
