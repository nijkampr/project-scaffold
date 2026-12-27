"""The store of the shares."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS incoming (
    fee TEXT PRIMARY KEY, order_no TEXT NOT NULL, shop TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS shares (
    id TEXT PRIMARY KEY, shop TEXT NOT NULL, fee TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL,
    corrects TEXT REFERENCES shares (id));
CREATE INDEX IF NOT EXISTS shares_of_a_fee ON shares (fee);
CREATE TABLE IF NOT EXISTS statements (
    id TEXT PRIMARY KEY, shop TEXT NOT NULL, week TEXT NOT NULL, cents INTEGER NOT NULL, sent_on TEXT NOT NULL,
    UNIQUE (shop, week));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def add(conn, shop, fee, cents, day, corrects=None):
    """Writes one share and returns its id."""
    ident = "SH-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM shares").fetchone()[0]
    conn.execute("INSERT INTO shares VALUES (?, ?, ?, ?, ?, ?)", (ident, shop, fee, cents, day, corrects))
    return ident
