"""The store of the shares of the shops."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS holders (pass_id TEXT PRIMARY KEY, holder TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS holders_by_member ON holders (holder);
CREATE TABLE IF NOT EXISTS incoming (
    seq INTEGER PRIMARY KEY, kind TEXT NOT NULL, order_no TEXT NOT NULL, member TEXT NOT NULL, shop TEXT NOT NULL,
    pass_id TEXT, fee_cents INTEGER NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS incoming_of_an_order ON incoming (order_no);
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, shop TEXT NOT NULL, kind TEXT NOT NULL, order_no TEXT NOT NULL, pass_id TEXT NOT NULL,
    cents INTEGER NOT NULL, day TEXT NOT NULL, corrects TEXT REFERENCES entries (id));
CREATE INDEX IF NOT EXISTS entries_of_an_order ON entries (order_no);
CREATE TABLE IF NOT EXISTS funds (pass_id TEXT PRIMARY KEY, cents INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS statements (id TEXT PRIMARY KEY, shop TEXT NOT NULL, week TEXT NOT NULL, cents INTEGER NOT NULL,
                                       sent_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "SE-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM entries").fetchone()[0]


def add(conn, shop, kind, order_no, pass_id, cents, day, corrects=None):
    """An entry, and the fund of its pass with it."""
    ident = next_id(conn)
    conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                 (ident, shop, kind, order_no, pass_id, cents, day, corrects))
    conn.execute("INSERT INTO funds VALUES (?, ?) ON CONFLICT (pass_id) DO UPDATE SET cents = cents + excluded.cents",
                 (pass_id, cents))
    return ident
