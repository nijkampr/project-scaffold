"""The store of the renewals."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS plans (
    member TEXT PRIMARY KEY, kind TEXT NOT NULL, paid_until TEXT NOT NULL, method TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS charges (
    id TEXT PRIMARY KEY, member TEXT NOT NULL, cents INTEGER NOT NULL, from_day TEXT NOT NULL, days INTEGER NOT NULL,
    state TEXT NOT NULL, made_on TEXT NOT NULL, answered_on TEXT);
CREATE INDEX IF NOT EXISTS charges_of_a_member ON charges (member);
CREATE TABLE IF NOT EXISTS repayments (
    charge TEXT PRIMARY KEY REFERENCES charges (id), cents INTEGER NOT NULL, day TEXT NOT NULL, who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    row = conn.execute("SELECT MAX(CAST(substr(id, 4) AS INTEGER)) FROM charges").fetchone()
    return "PG-%d" % ((row[0] or 70000) + 1)
