"""The store of the statements."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS incoming (
    ref TEXT PRIMARY KEY, driver TEXT NOT NULL, order_no TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, driver TEXT NOT NULL, order_no TEXT NOT NULL, ref TEXT NOT NULL, cents INTEGER NOT NULL,
    day TEXT NOT NULL, statement TEXT);
CREATE INDEX IF NOT EXISTS entries_of_a_driver ON entries (driver, day);
CREATE TABLE IF NOT EXISTS statements (
    id TEXT PRIMARY KEY, driver TEXT NOT NULL, week TEXT NOT NULL, cents INTEGER NOT NULL, sent_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "TE-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM entries").fetchone()[0]
