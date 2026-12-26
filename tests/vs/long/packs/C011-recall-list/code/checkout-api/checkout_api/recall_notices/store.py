"""The store of the warnings."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    order_no TEXT PRIMARY KEY, customer TEXT NOT NULL, hall TEXT NOT NULL, placed_at TEXT NOT NULL,
    deliver_on TEXT NOT NULL, state TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS orders_by_time ON orders (hall, placed_at);
CREATE TABLE IF NOT EXISTS lines (
    order_no TEXT NOT NULL, article TEXT NOT NULL, packs INTEGER NOT NULL, PRIMARY KEY (order_no, article));
CREATE TABLE IF NOT EXISTS picks (
    order_no TEXT NOT NULL, article TEXT NOT NULL, packs INTEGER NOT NULL, picked_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS picks_of_an_order ON picks (order_no, article);
CREATE TABLE IF NOT EXISTS notices (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, supplier TEXT NOT NULL, number TEXT NOT NULL, article TEXT NOT NULL,
    kind TEXT NOT NULL, state TEXT NOT NULL, made_on TEXT NOT NULL, sent_on TEXT,
    corrects TEXT REFERENCES notices (id));
CREATE INDEX IF NOT EXISTS notices_of_an_order ON notices (order_no, supplier, number);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "RN-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM notices").fetchone()[0]
