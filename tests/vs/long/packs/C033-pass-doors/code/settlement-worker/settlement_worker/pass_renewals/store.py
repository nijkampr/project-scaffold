"""The store of the renewals of passes."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS passes (
    id TEXT PRIMARY KEY, member TEXT NOT NULL, plan TEXT NOT NULL, until_day TEXT NOT NULL, renew INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS charges (
    id TEXT PRIMARY KEY, pass_id TEXT NOT NULL REFERENCES passes (id), from_day TEXT NOT NULL, to_day TEXT NOT NULL,
    cents INTEGER NOT NULL, how TEXT NOT NULL, state TEXT NOT NULL, made_on TEXT NOT NULL, answered_on TEXT);
CREATE INDEX IF NOT EXISTS charges_of_a_pass ON charges (pass_id);
CREATE TABLE IF NOT EXISTS paybacks (
    charge TEXT PRIMARY KEY REFERENCES charges (id), cents INTEGER NOT NULL, day TEXT NOT NULL, state TEXT NOT NULL,
    who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "CH-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM charges").fetchone()[0]
