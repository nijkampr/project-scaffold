"""The store of the discount room."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS periods (
    id TEXT PRIMARY KEY, first_day TEXT NOT NULL, last_day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS orders (
    order_no TEXT PRIMARY KEY, staff TEXT NOT NULL, placed_at TEXT NOT NULL, entitled INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS lines (
    order_no TEXT NOT NULL, line INTEGER NOT NULL, sku TEXT NOT NULL, cents INTEGER NOT NULL, eligible INTEGER NOT NULL,
    PRIMARY KEY (order_no, line));
CREATE TABLE IF NOT EXISTS handovers (
    order_no TEXT NOT NULL, part INTEGER NOT NULL, hall TEXT NOT NULL, received_at TEXT NOT NULL,
    PRIMARY KEY (order_no, part));
CREATE TABLE IF NOT EXISTS returns (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, line INTEGER NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS returns_of_an_order ON returns (order_no);
CREATE TABLE IF NOT EXISTS credits (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, staff TEXT NOT NULL, period TEXT NOT NULL REFERENCES periods (id),
    day TEXT NOT NULL, cents INTEGER NOT NULL, state TEXT NOT NULL, paid_on TEXT, corrects TEXT REFERENCES credits (id));
CREATE INDEX IF NOT EXISTS credits_of_a_period ON credits (staff, period);
CREATE TABLE IF NOT EXISTS givebacks (
    return_id TEXT PRIMARY KEY REFERENCES returns (id), order_no TEXT NOT NULL, staff TEXT NOT NULL, cents INTEGER NOT NULL,
    day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS write_offs (
    credit TEXT PRIMARY KEY REFERENCES credits (id), cents INTEGER NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "SC-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM credits").fetchone()[0]
