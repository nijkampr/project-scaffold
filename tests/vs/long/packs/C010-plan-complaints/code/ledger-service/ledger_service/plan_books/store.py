"""The store of the books of the plans."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS incoming (
    charge TEXT PRIMARY KEY, member TEXT NOT NULL, cents INTEGER NOT NULL, from_day TEXT NOT NULL, days INTEGER NOT NULL,
    day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS stopped (charge TEXT PRIMARY KEY REFERENCES incoming (charge), day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, charge TEXT NOT NULL, kind TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS entries_of_a_charge ON entries (charge);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def add(conn, charge, kind, cents, day):
    row = conn.execute("SELECT MAX(CAST(substr(id, 4) AS INTEGER)) FROM entries").fetchone()
    ident = "PE-%d" % ((row[0] or 50000) + 1)
    conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?)", (ident, charge, kind, cents, day))
    return ident
