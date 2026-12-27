"""The store of the money back."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS refusals (
    msg TEXT PRIMARY KEY, pick TEXT NOT NULL, packs INTEGER NOT NULL, reason TEXT NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS debited (pick TEXT PRIMARY KEY, cents INTEGER NOT NULL, sub_qty INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS credits (
    id TEXT PRIMARY KEY, refusal TEXT NOT NULL REFERENCES refusals (msg), pick TEXT NOT NULL, cents INTEGER NOT NULL,
    day TEXT NOT NULL, state TEXT NOT NULL, sent_on TEXT);
CREATE INDEX IF NOT EXISTS credits_of_a_refusal ON credits (refusal);
CREATE TABLE IF NOT EXISTS by_hand (pick TEXT PRIMARY KEY, cents INTEGER NOT NULL, who TEXT NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "SC-%d" % (conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) FROM credits").fetchone()[0] + 1)
