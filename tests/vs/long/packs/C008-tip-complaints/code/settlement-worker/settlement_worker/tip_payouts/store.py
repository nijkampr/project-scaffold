"""The store of the payouts."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    order_no TEXT PRIMARY KEY, driver TEXT NOT NULL, carrier TEXT NOT NULL, cents INTEGER NOT NULL,
    delivered_on TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS lines (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, driver TEXT NOT NULL, carrier TEXT NOT NULL, cents INTEGER NOT NULL,
    state TEXT NOT NULL, made_on TEXT NOT NULL, sent_on TEXT, corrects TEXT REFERENCES lines (id));
CREATE INDEX IF NOT EXISTS lines_of_an_order ON lines (order_no);
CREATE TABLE IF NOT EXISTS by_hand (
    order_no TEXT PRIMARY KEY, driver TEXT NOT NULL, cents INTEGER NOT NULL, who TEXT NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM " + table).fetchone()[0])
