"""The store of the books of the shops."""
import sqlite3

SCHEMA = """

CREATE TABLE IF NOT EXISTS products (sku TEXT PRIMARY KEY, name TEXT NOT NULL, vat INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS orders (order_no TEXT PRIMARY KEY, shop TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS incoming (
    ref TEXT PRIMARY KEY, order_no TEXT NOT NULL, sku TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, shop TEXT NOT NULL, ref TEXT NOT NULL, order_no TEXT NOT NULL, cents INTEGER NOT NULL,
    vat INTEGER NOT NULL, day TEXT NOT NULL, corrects TEXT REFERENCES entries (id));
CREATE INDEX IF NOT EXISTS entries_of_a_ref ON entries (ref);
CREATE TABLE IF NOT EXISTS statements (
    id TEXT PRIMARY KEY, shop TEXT NOT NULL, week TEXT NOT NULL, cents INTEGER NOT NULL, vat INTEGER NOT NULL,
    sent_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM " + table).fetchone()[0])
