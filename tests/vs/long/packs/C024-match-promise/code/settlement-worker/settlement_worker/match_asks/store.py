"""The store of the matches settled at the door."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS lines (
    order_no TEXT NOT NULL, article TEXT NOT NULL, units INTEGER NOT NULL, cents_each INTEGER NOT NULL,
    PRIMARY KEY (order_no, article));
CREATE TABLE IF NOT EXISTS offers (
    list INTEGER NOT NULL, rival TEXT NOT NULL, day TEXT NOT NULL, article TEXT NOT NULL, cents INTEGER NOT NULL,
    off TEXT, PRIMARY KEY (list, article));
CREATE INDEX IF NOT EXISTS offers_of_a_day ON offers (article, day);
CREATE TABLE IF NOT EXISTS asks (
    id TEXT PRIMARY KEY, msg TEXT NOT NULL, order_no TEXT NOT NULL, article TEXT NOT NULL, units INTEGER NOT NULL,
    cents INTEGER NOT NULL, day TEXT NOT NULL, UNIQUE (order_no, article));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "MA-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM asks").fetchone()[0]
