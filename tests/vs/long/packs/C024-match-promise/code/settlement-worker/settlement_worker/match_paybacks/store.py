"""The store of the paybacks of the price match promise."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (order_no TEXT PRIMARY KEY, shop TEXT NOT NULL, ordered_on TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS lines (
    order_no TEXT NOT NULL, article TEXT NOT NULL, units INTEGER NOT NULL, cents_each INTEGER NOT NULL,
    PRIMARY KEY (order_no, article));
CREATE TABLE IF NOT EXISTS handed (
    msg TEXT NOT NULL, order_no TEXT NOT NULL, article TEXT NOT NULL, units INTEGER NOT NULL, day TEXT NOT NULL,
    PRIMARY KEY (msg, article));
CREATE INDEX IF NOT EXISTS handed_of_an_order ON handed (order_no);
CREATE TABLE IF NOT EXISTS offers (
    list INTEGER NOT NULL, rival TEXT NOT NULL, day TEXT NOT NULL, article TEXT NOT NULL, cents INTEGER NOT NULL,
    off TEXT, PRIMARY KEY (list, article));
CREATE INDEX IF NOT EXISTS offers_of_a_day ON offers (article, day);
CREATE TABLE IF NOT EXISTS asked (order_no TEXT NOT NULL, article TEXT NOT NULL, PRIMARY KEY (order_no, article));
CREATE TABLE IF NOT EXISTS paybacks (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, cents INTEGER NOT NULL, state TEXT NOT NULL, made_on TEXT NOT NULL,
    sent_on TEXT, corrects TEXT REFERENCES paybacks (id));
CREATE INDEX IF NOT EXISTS paybacks_of_an_order ON paybacks (order_no);
CREATE TABLE IF NOT EXISTS payback_lines (
    payback TEXT NOT NULL REFERENCES paybacks (id), article TEXT NOT NULL, units INTEGER NOT NULL, ours INTEGER NOT NULL,
    theirs INTEGER NOT NULL, PRIMARY KEY (payback, article));
CREATE TABLE IF NOT EXISTS by_hand (order_no TEXT PRIMARY KEY, cents INTEGER NOT NULL, who TEXT NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS write_offs (
    payback TEXT PRIMARY KEY REFERENCES paybacks (id), cents INTEGER NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "MP-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM paybacks").fetchone()[0]
