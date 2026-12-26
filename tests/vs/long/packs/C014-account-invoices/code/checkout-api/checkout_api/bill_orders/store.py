"""The store of bill orders."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS agreements (
    id TEXT PRIMARY KEY, account TEXT NOT NULL, product TEXT NOT NULL, cents INTEGER NOT NULL, from_day TEXT NOT NULL,
    entered_on TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS agreements_of_an_account ON agreements (account, product);
CREATE TABLE IF NOT EXISTS lines (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, account TEXT NOT NULL, product TEXT NOT NULL, qty INTEGER NOT NULL,
    kind TEXT NOT NULL, deliver_on TEXT NOT NULL, state TEXT NOT NULL, cents_each INTEGER);
CREATE INDEX IF NOT EXISTS lines_of_a_day ON lines (deliver_on);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
