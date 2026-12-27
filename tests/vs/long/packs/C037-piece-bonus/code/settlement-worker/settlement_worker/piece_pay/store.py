"""The slips, and what was paid by hand."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS slips (id TEXT PRIMARY KEY, picker TEXT NOT NULL, day TEXT NOT NULL, points INTEGER NOT NULL,
    errors INTEGER NOT NULL, cents INTEGER NOT NULL, state TEXT NOT NULL, made_on TEXT NOT NULL, sent_on TEXT, corrects TEXT);
CREATE TABLE IF NOT EXISTS by_hand (picker TEXT NOT NULL, day TEXT NOT NULL, cents INTEGER NOT NULL, who TEXT NOT NULL,
    paid_on TEXT NOT NULL, PRIMARY KEY (picker, day));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    row = conn.execute("SELECT MAX(CAST(substr(id, 4) AS INTEGER)) FROM slips").fetchone()
    return "PS-%d" % ((row[0] or 0) + 1)
