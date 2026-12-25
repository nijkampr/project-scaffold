"""The store of the intake: what the suppliers sent, and the lots they named."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS inbox (
    seq INTEGER PRIMARY KEY, supplier TEXT NOT NULL, number TEXT NOT NULL, revision INTEGER NOT NULL,
    article TEXT NOT NULL, lots TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS recalls (
    supplier TEXT NOT NULL, number TEXT NOT NULL, article TEXT NOT NULL, first_at TEXT NOT NULL,
    PRIMARY KEY (supplier, number));
CREATE TABLE IF NOT EXISTS lots (
    supplier TEXT NOT NULL, number TEXT NOT NULL, article TEXT NOT NULL, lot TEXT NOT NULL, at TEXT NOT NULL,
    PRIMARY KEY (supplier, number, lot));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
