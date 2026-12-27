"""What is on each card, move by move."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS cards (id TEXT PRIMARY KEY, seller TEXT NOT NULL, sold_on TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS moves (
    id TEXT PRIMARY KEY, card TEXT NOT NULL REFERENCES cards (id), kind TEXT NOT NULL, cents INTEGER NOT NULL, order_no TEXT,
    ref TEXT, day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS moves_of_a_card ON moves (card);
CREATE INDEX IF NOT EXISTS moves_of_an_order ON moves (order_no);
CREATE INDEX IF NOT EXISTS moves_of_a_ref ON moves (ref);
CREATE TABLE IF NOT EXISTS pays (
    msg TEXT PRIMARY KEY, order_no TEXT NOT NULL, card TEXT NOT NULL, cents INTEGER NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS cancels (order_no TEXT PRIMARY KEY, at TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "GM-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM moves").fetchone()[0]


def balance(conn, card):
    return conn.execute("SELECT COALESCE(SUM(cents), 0) FROM moves WHERE card = ?", (card,)).fetchone()[0]


def add(conn, card, kind, cents, day, order_no=None, ref=None):
    """A move on a card. A move is never changed or removed."""
    ident = next_id(conn)
    conn.execute("INSERT INTO moves VALUES (?, ?, ?, ?, ?, ?, ?)", (ident, card, kind, cents, order_no, ref, day))
    return ident
