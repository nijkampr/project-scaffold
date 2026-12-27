"""The store of the charges for changes of address."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS charges (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, move TEXT NOT NULL, hall TEXT NOT NULL, cents INTEGER NOT NULL,
    state TEXT NOT NULL, made_on TEXT NOT NULL, sent_on TEXT, corrects TEXT REFERENCES charges (id));
CREATE INDEX IF NOT EXISTS charges_of_an_order ON charges (order_no);
CREATE TABLE IF NOT EXISTS write_offs (charge TEXT PRIMARY KEY REFERENCES charges (id), cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS by_hand (order_no TEXT PRIMARY KEY, cents INTEGER NOT NULL, who TEXT NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "ZC-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM charges").fetchone()[0]


def add(conn, order_no, move, hall, cents, day, corrects=None):
    ident = next_id(conn)
    conn.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, 'open', ?, NULL, ?)",
                 (ident, order_no, move, hall, cents, day, corrects))
    return ident
