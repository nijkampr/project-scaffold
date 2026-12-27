"""What is on the statements, and what is not on one yet."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS caps (carrier TEXT PRIMARY KEY, cap_cents INTEGER);
CREATE TABLE IF NOT EXISTS lines (
    id TEXT PRIMARY KEY, round TEXT NOT NULL, carrier TEXT NOT NULL, day TEXT NOT NULL, cents INTEGER NOT NULL,
    statement TEXT);
CREATE TABLE IF NOT EXISTS statements (
    id TEXT PRIMARY KEY, carrier TEXT NOT NULL, week TEXT NOT NULL, rounds_cents INTEGER NOT NULL,
    cards_cents INTEGER NOT NULL DEFAULT 0, cents INTEGER NOT NULL, made_on TEXT NOT NULL, state TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
