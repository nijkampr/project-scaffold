"""The store of the refunds. lines: what was on an order and what was paid for each piece."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS lines (
    order_no TEXT NOT NULL, article TEXT NOT NULL, name TEXT NOT NULL, pieces INTEGER NOT NULL, cents INTEGER NOT NULL,
    PRIMARY KEY (order_no, article));
CREATE TABLE IF NOT EXISTS reports (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, name TEXT NOT NULL, pieces INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS refunds (
    id TEXT PRIMARY KEY, report TEXT NOT NULL REFERENCES reports (id), cents INTEGER NOT NULL, state TEXT NOT NULL,
    day TEXT NOT NULL, paid_on TEXT, who TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS refunds_of_a_report ON refunds (report);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "DF-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM refunds").fetchone()[0]
