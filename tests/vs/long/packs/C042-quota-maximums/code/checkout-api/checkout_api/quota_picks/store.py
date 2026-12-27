"""The store of the picking, as far as the maximums go."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    order_no TEXT PRIMARY KEY, hall TEXT NOT NULL, postcode TEXT NOT NULL, house TEXT NOT NULL, addition TEXT NOT NULL,
    day TEXT NOT NULL, placed_at TEXT NOT NULL, state TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS orders_of_a_day ON orders (day, state);
CREATE INDEX IF NOT EXISTS orders_of_a_door ON orders (postcode, house, day);
CREATE TABLE IF NOT EXISTS lines (
    order_no TEXT NOT NULL REFERENCES orders (order_no), product TEXT NOT NULL, name TEXT NOT NULL, units INTEGER NOT NULL,
    PRIMARY KEY (order_no, product));
CREATE TABLE IF NOT EXISTS removals (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL REFERENCES orders (order_no), product TEXT NOT NULL, name TEXT NOT NULL,
    hall TEXT NOT NULL, units INTEGER NOT NULL, limit_units INTEGER NOT NULL, day TEXT NOT NULL, at TEXT NOT NULL,
    of_removal TEXT REFERENCES removals (id));
CREATE INDEX IF NOT EXISTS removals_of_an_order ON removals (order_no, product);
CREATE TABLE IF NOT EXISTS makegoods (
    removal TEXT PRIMARY KEY REFERENCES removals (id), units INTEGER NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "QX-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM removals").fetchone()[0]
