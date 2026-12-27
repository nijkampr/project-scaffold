"""The store of the refunds of passes."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS charges (
    id TEXT PRIMARY KEY, pass_id TEXT NOT NULL, from_day TEXT NOT NULL, to_day TEXT NOT NULL, cents INTEGER NOT NULL,
    paid_on TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS paid_of_a_pass ON charges (pass_id);
CREATE TABLE IF NOT EXISTS cancels (pass_id TEXT PRIMARY KEY, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS refunds (
    charge TEXT PRIMARY KEY REFERENCES charges (id), pass_id TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL,
    state TEXT NOT NULL, who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
