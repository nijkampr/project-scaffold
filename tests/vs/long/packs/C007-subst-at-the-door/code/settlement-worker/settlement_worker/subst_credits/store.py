"""The store of the money back."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS picks (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, line INTEGER NOT NULL, short INTEGER NOT NULL, cents_each INTEGER NOT NULL,
    sub_packs INTEGER NOT NULL, sub_cents_each INTEGER NOT NULL, rule TEXT NOT NULL, picked_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS picks_of_a_line ON picks (order_no, line);
CREATE TABLE IF NOT EXISTS refusals (
    msg TEXT PRIMARY KEY, order_no TEXT NOT NULL, line INTEGER NOT NULL, packs INTEGER NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS differences (
    id TEXT PRIMARY KEY, pick TEXT NOT NULL, cents INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS differences_taken_over ON differences (pick);
CREATE TABLE IF NOT EXISTS credits (
    id TEXT PRIMARY KEY, msg TEXT NOT NULL REFERENCES refusals (msg), pick TEXT NOT NULL REFERENCES picks (id),
    order_no TEXT NOT NULL, cents INTEGER NOT NULL, state TEXT NOT NULL, made_on TEXT NOT NULL, sent_on TEXT,
    corrects TEXT REFERENCES credits (id));
CREATE INDEX IF NOT EXISTS credits_of_a_refusal ON credits (msg);
CREATE TABLE IF NOT EXISTS write_offs (
    credit TEXT PRIMARY KEY REFERENCES credits (id), cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS by_hand (
    pick TEXT PRIMARY KEY REFERENCES picks (id), cents INTEGER NOT NULL, who TEXT NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "CR-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM credits").fetchone()[0]
