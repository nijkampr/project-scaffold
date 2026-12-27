"""The store of the money that goes back."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS repays (
    id TEXT PRIMARY KEY, line TEXT NOT NULL, shop TEXT NOT NULL, payer TEXT NOT NULL, cents INTEGER NOT NULL,
    state TEXT NOT NULL, made_on TEXT NOT NULL, sent_on TEXT, corrects TEXT REFERENCES repays (id));
CREATE INDEX IF NOT EXISTS repays_of_a_line ON repays (line);
CREATE TABLE IF NOT EXISTS desk (
    line TEXT PRIMARY KEY, cents INTEGER NOT NULL, who TEXT NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "RP-%d" % (conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) FROM repays").fetchone()[0] + 1)
