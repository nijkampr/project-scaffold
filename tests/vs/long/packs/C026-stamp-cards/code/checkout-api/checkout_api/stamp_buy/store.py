"""The store of the stamps that are bought."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS asks (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, account TEXT NOT NULL, shop TEXT NOT NULL, amount INTEGER NOT NULL,
    unit TEXT NOT NULL, via TEXT NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS buys (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, account TEXT NOT NULL, shop TEXT NOT NULL, stamps INTEGER NOT NULL,
    day TEXT NOT NULL, made_on TEXT NOT NULL, corrects TEXT REFERENCES buys (id), who TEXT NOT NULL DEFAULT 'run');
CREATE INDEX IF NOT EXISTS buys_of_an_order ON buys (order_no);
CREATE TABLE IF NOT EXISTS cards (
    id TEXT PRIMARY KEY, account TEXT NOT NULL, stamps INTEGER NOT NULL, state TEXT NOT NULL, full_on TEXT);
CREATE INDEX IF NOT EXISTS cards_of_an_account ON cards (account);
CREATE TABLE IF NOT EXISTS parts (
    buy TEXT NOT NULL REFERENCES buys (id), card TEXT NOT NULL REFERENCES cards (id), stamps INTEGER NOT NULL,
    PRIMARY KEY (buy, card));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_card(conn):
    return "SC-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM cards").fetchone()[0]


def next_buy(conn):
    return "SB-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM buys").fetchone()[0]
