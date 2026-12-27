"""The pickers, their contracts, and the lines that go to the payroll and the agencies."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS pickers (id TEXT PRIMARY KEY, name TEXT NOT NULL, hall TEXT NOT NULL, agency TEXT);
CREATE TABLE IF NOT EXISTS lines (id TEXT PRIMARY KEY, slip TEXT NOT NULL, picker TEXT NOT NULL, day TEXT NOT NULL,
    payee TEXT NOT NULL, cents INTEGER NOT NULL, state TEXT NOT NULL, made_on TEXT NOT NULL, sent_on TEXT, takes_back TEXT);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    row = conn.execute("SELECT MAX(CAST(substr(id, 4) AS INTEGER)) FROM lines").fetchone()
    return "PL-%d" % ((row[0] or 0) + 1)
