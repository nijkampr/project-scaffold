"""The store of the refunds for what was taken off."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS prices (
    product TEXT PRIMARY KEY, name TEXT NOT NULL, cents INTEGER NOT NULL, own INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS facts (
    removal TEXT PRIMARY KEY, order_no TEXT NOT NULL, product TEXT NOT NULL, name TEXT NOT NULL, units INTEGER NOT NULL,
    day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS refunds (
    id TEXT PRIMARY KEY, removal TEXT NOT NULL REFERENCES facts (removal), order_no TEXT NOT NULL, cents INTEGER NOT NULL,
    state TEXT NOT NULL, made_on TEXT NOT NULL, sent_on TEXT, corrects TEXT REFERENCES refunds (id));
CREATE INDEX IF NOT EXISTS refunds_of_a_removal ON refunds (removal);
CREATE TABLE IF NOT EXISTS by_hand (
    removal TEXT PRIMARY KEY REFERENCES facts (removal), cents INTEGER NOT NULL, who TEXT NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "QF-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM refunds").fetchone()[0]
