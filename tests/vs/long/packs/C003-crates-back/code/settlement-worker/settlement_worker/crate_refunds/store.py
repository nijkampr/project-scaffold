"""The store of the crate refunds."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS deposits (
    order_no TEXT NOT NULL, size TEXT NOT NULL, crates INTEGER NOT NULL, cents_each INTEGER, day TEXT NOT NULL,
    PRIMARY KEY (order_no, size));
CREATE TABLE IF NOT EXISTS returns (
    id TEXT PRIMARY KEY, number INTEGER NOT NULL, intake TEXT NOT NULL, point TEXT NOT NULL, order_no TEXT NOT NULL,
    size TEXT NOT NULL, crates INTEGER NOT NULL, state TEXT NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS returns_by_number ON returns (number);
CREATE TABLE IF NOT EXISTS refunds (
    id TEXT PRIMARY KEY, return_id TEXT NOT NULL REFERENCES returns (id), order_no TEXT NOT NULL, cents INTEGER NOT NULL,
    state TEXT NOT NULL, made_on TEXT NOT NULL, sent_on TEXT, corrects TEXT REFERENCES refunds (id));
CREATE INDEX IF NOT EXISTS refunds_of_a_return ON refunds (return_id);
CREATE TABLE IF NOT EXISTS by_hand (
    return_id TEXT PRIMARY KEY REFERENCES returns (id), cents INTEGER NOT NULL, who TEXT NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS write_offs (
    refund TEXT PRIMARY KEY REFERENCES refunds (id), cents INTEGER NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "RF-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM refunds").fetchone()[0]
