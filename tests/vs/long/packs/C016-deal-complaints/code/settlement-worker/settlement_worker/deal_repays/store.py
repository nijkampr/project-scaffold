"""The store of deal_repays."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS lines (
    order_no TEXT NOT NULL, sku TEXT NOT NULL, units INTEGER NOT NULL, each_cents INTEGER NOT NULL,
    discount_cents INTEGER NOT NULL, kind TEXT NOT NULL, day TEXT NOT NULL, PRIMARY KEY (order_no, sku));
CREATE TABLE IF NOT EXISTS shorts (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, sku TEXT NOT NULL, missing INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS repays (
    id TEXT PRIMARY KEY, short_id TEXT NOT NULL REFERENCES shorts (id), order_no TEXT NOT NULL, cents INTEGER NOT NULL,
    state TEXT NOT NULL, made_on TEXT NOT NULL, sent_on TEXT, corrects TEXT REFERENCES repays (id));
CREATE INDEX IF NOT EXISTS repays_of_a_short ON repays (short_id);
CREATE TABLE IF NOT EXISTS by_hand (
    short_id TEXT PRIMARY KEY REFERENCES shorts (id), cents INTEGER NOT NULL, who TEXT NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "RP-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM repays").fetchone()[0]
