"""The store of the interest of the cards."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS incoming (card TEXT PRIMARY KEY, shop TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, shop TEXT NOT NULL, card TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL, statement TEXT);
CREATE TABLE IF NOT EXISTS statements (
    id TEXT PRIMARY KEY, shop TEXT NOT NULL, from_day TEXT NOT NULL, cents INTEGER NOT NULL, sent_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_entry(conn):
    return "SX-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM entries").fetchone()[0]
