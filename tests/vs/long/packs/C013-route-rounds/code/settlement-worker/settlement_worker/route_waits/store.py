"""The store of the waiting times."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS vans (van TEXT PRIMARY KEY, carrier TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS rounds (id TEXT PRIMARY KEY, day TEXT NOT NULL, van TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS waits (
    id TEXT PRIMARY KEY, round TEXT NOT NULL, minutes INTEGER NOT NULL, source TEXT NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS waits_of_a_round ON waits (round);
CREATE TABLE IF NOT EXISTS lines (
    id TEXT PRIMARY KEY, round TEXT NOT NULL REFERENCES rounds (id), carrier TEXT NOT NULL, minutes INTEGER NOT NULL,
    cents INTEGER NOT NULL, made_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
