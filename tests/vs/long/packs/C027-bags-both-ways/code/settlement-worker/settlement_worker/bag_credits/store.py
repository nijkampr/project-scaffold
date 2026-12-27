"""The store of the bag credits."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS had (
    order_no TEXT PRIMARY KEY, customer TEXT NOT NULL, cool INTEGER NOT NULL, day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS had_of_a_customer ON had (customer);
CREATE TABLE IF NOT EXISTS handins (
    msg TEXT PRIMARY KEY, order_no TEXT NOT NULL, customer TEXT NOT NULL, cool INTEGER NOT NULL, day TEXT NOT NULL,
    done INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS credits (
    id TEXT PRIMARY KEY, msg TEXT NOT NULL REFERENCES handins (msg), customer TEXT NOT NULL, cents INTEGER NOT NULL,
    state TEXT NOT NULL, day TEXT NOT NULL, paid_on TEXT, corrects TEXT REFERENCES credits (id));
CREATE INDEX IF NOT EXISTS credits_of_a_handin ON credits (msg);
CREATE TABLE IF NOT EXISTS write_offs (credit TEXT PRIMARY KEY REFERENCES credits (id), cents INTEGER NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "CR-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM credits").fetchone()[0]
