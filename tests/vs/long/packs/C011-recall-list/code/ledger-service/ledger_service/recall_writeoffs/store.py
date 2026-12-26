"""The store of the write-offs of goods that were called back."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
    article TEXT PRIMARY KEY, name TEXT NOT NULL, cost_cents INTEGER NOT NULL, per_case INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS counts (
    id TEXT PRIMARY KEY, supplier TEXT NOT NULL, number TEXT NOT NULL, hall TEXT NOT NULL, article TEXT NOT NULL,
    lot TEXT NOT NULL, qty INTEGER NOT NULL, unit TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, count_id TEXT NOT NULL, hall TEXT NOT NULL, article TEXT NOT NULL, packs INTEGER NOT NULL,
    cents INTEGER NOT NULL, day TEXT NOT NULL, corrects TEXT REFERENCES entries (id));
CREATE INDEX IF NOT EXISTS entries_of_a_count ON entries (count_id);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "WE-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM entries").fetchone()[0]
