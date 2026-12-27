"""The store of the stand-ins at picking."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS switches (account TEXT NOT NULL, allowed INTEGER NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS switches_of_an_account ON switches (account);
CREATE TABLE IF NOT EXISTS picks (
    msg TEXT PRIMARY KEY, order_no TEXT NOT NULL, line INTEGER NOT NULL, account TEXT NOT NULL, shop TEXT NOT NULL,
    hall TEXT NOT NULL, article TEXT NOT NULL, packs INTEGER NOT NULL, short INTEGER NOT NULL, cents_each INTEGER NOT NULL,
    sub_article TEXT NOT NULL, sub_qty INTEGER NOT NULL, sub_cents INTEGER NOT NULL, at TEXT NOT NULL,
    ok INTEGER NOT NULL, state TEXT NOT NULL DEFAULT 'in');
CREATE INDEX IF NOT EXISTS picks_of_a_line ON picks (order_no, line);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
