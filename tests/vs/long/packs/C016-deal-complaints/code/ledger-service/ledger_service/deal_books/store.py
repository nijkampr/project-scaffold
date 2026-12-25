"""The store of deal_books."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS incoming (
    msg TEXT PRIMARY KEY, order_no TEXT NOT NULL, rev INTEGER NOT NULL, shop TEXT NOT NULL, cents INTEGER NOT NULL,
    day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS incoming_of_an_order ON incoming (order_no);
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, msg TEXT, shop TEXT NOT NULL, order_no TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL,
    corrects TEXT REFERENCES entries (id));
CREATE INDEX IF NOT EXISTS entries_of_an_order ON entries (order_no);
CREATE TABLE IF NOT EXISTS statements (
    id TEXT PRIMARY KEY, shop TEXT NOT NULL, week_from TEXT NOT NULL, cents INTEGER NOT NULL, sent_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "DE-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM entries").fetchone()[0]
