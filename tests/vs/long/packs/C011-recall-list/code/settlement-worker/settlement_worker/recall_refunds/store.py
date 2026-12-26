"""The store of the money for goods that were called back."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS money (
    id INTEGER PRIMARY KEY, order_no TEXT NOT NULL, article TEXT NOT NULL, kind TEXT NOT NULL,
    cents INTEGER NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS money_of_an_order ON money (order_no, article);
CREATE TABLE IF NOT EXISTS by_hand (
    order_no TEXT NOT NULL, supplier TEXT NOT NULL, number TEXT NOT NULL, cents INTEGER NOT NULL, who TEXT NOT NULL,
    day TEXT NOT NULL, PRIMARY KEY (order_no, supplier, number));
CREATE TABLE IF NOT EXISTS refunds (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, supplier TEXT NOT NULL, number TEXT NOT NULL, article TEXT NOT NULL,
    cents INTEGER NOT NULL, state TEXT NOT NULL, made_on TEXT NOT NULL, sent_on TEXT);
CREATE INDEX IF NOT EXISTS refunds_of_an_order ON refunds (order_no, supplier, number);
CREATE TABLE IF NOT EXISTS write_offs (
    refund TEXT PRIMARY KEY REFERENCES refunds (id), cents INTEGER NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "RM-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM refunds").fetchone()[0]
