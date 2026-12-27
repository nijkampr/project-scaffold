"""The store of the late credits."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS deliveries (
    drop_id TEXT PRIMARY KEY, order_no TEXT NOT NULL, shop TEXT NOT NULL, day TEXT NOT NULL, hall TEXT NOT NULL,
    route TEXT NOT NULL, carrier TEXT NOT NULL, starts TEXT NOT NULL, ends TEXT NOT NULL, arrived TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS credits (
    id TEXT PRIMARY KEY, drop_id TEXT NOT NULL, order_no TEXT NOT NULL, shop TEXT NOT NULL, day TEXT NOT NULL,
    cents INTEGER NOT NULL, state TEXT NOT NULL, made_on TEXT NOT NULL, sent_on TEXT, who TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS credits_of_an_order ON credits (order_no);
CREATE INDEX IF NOT EXISTS credits_of_a_drop ON credits (drop_id);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    number = conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 1000) + 1 FROM credits").fetchone()[0]
    return "WC-%d" % number
