"""The store of the receipts."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS receipts (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, door TEXT NOT NULL, state TEXT NOT NULL, made_on TEXT NOT NULL, sent_on TEXT,
    corrects TEXT REFERENCES receipts (id));
CREATE INDEX IF NOT EXISTS receipts_of_an_order ON receipts (order_no);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def add(conn, order_no, door, day, corrects=None):
    ident = "RC-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM receipts").fetchone()[0]
    conn.execute("INSERT INTO receipts VALUES (?, ?, ?, 'open', ?, NULL, ?)", (ident, order_no, door, day, corrects))
    return ident
