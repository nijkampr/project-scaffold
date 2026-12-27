"""The store of the roll cages."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS contracts (
    carrier TEXT NOT NULL, from_day TEXT NOT NULL, cap_cents INTEGER NOT NULL, PRIMARY KEY (carrier, from_day));
CREATE TABLE IF NOT EXISTS cages (
    id TEXT PRIMARY KEY, carrier TEXT NOT NULL, value_cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS charges (
    id TEXT PRIMARY KEY, cage TEXT NOT NULL REFERENCES cages (id), carrier TEXT NOT NULL, cents INTEGER NOT NULL,
    day TEXT NOT NULL, state TEXT NOT NULL, sent_on TEXT, corrects TEXT REFERENCES charges (id));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "RC-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM charges").fetchone()[0]
