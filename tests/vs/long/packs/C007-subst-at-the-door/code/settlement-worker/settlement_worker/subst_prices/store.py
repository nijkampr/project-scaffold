"""The store of the price differences."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS picks (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, line INTEGER NOT NULL, packs INTEGER NOT NULL, short INTEGER NOT NULL,
    cents_each INTEGER NOT NULL, sub_packs INTEGER NOT NULL, sub_cents_each INTEGER NOT NULL, rule TEXT NOT NULL,
    picked_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS differences (
    id TEXT PRIMARY KEY, pick TEXT NOT NULL REFERENCES picks (id), order_no TEXT NOT NULL, cents INTEGER NOT NULL,
    state TEXT NOT NULL, made_on TEXT NOT NULL, sent_on TEXT, corrects TEXT REFERENCES differences (id));
CREATE INDEX IF NOT EXISTS differences_of_a_pick ON differences (pick);
CREATE TABLE IF NOT EXISTS write_offs (
    difference TEXT PRIMARY KEY REFERENCES differences (id), cents INTEGER NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "PD-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM differences").fetchone()[0]
