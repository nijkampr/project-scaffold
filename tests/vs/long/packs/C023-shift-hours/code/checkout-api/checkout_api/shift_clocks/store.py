"""The store of the clocks."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS drivers (id TEXT PRIMARY KEY, name TEXT NOT NULL, carrier TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS badges (badge TEXT PRIMARY KEY, driver TEXT NOT NULL REFERENCES drivers (id), since TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS taps (
    id TEXT PRIMARY KEY, terminal TEXT NOT NULL, badge TEXT NOT NULL, name TEXT, kind TEXT NOT NULL, at TEXT NOT NULL,
    stint TEXT);
CREATE INDEX IF NOT EXISTS taps_without_a_stint ON taps (stint, at);
CREATE TABLE IF NOT EXISTS stints (
    id TEXT PRIMARY KEY, driver TEXT NOT NULL REFERENCES drivers (id), day TEXT NOT NULL, start TEXT NOT NULL,
    end TEXT NOT NULL, state TEXT NOT NULL, closed_by TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "ST-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM stints").fetchone()[0]
