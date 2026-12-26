"""The store of what comes back with the drivers."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
    article TEXT PRIMARY KEY, name TEXT NOT NULL, cost_cents INTEGER NOT NULL, per_case INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS taken (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, article TEXT NOT NULL, qty INTEGER NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS entries (
    taken TEXT PRIMARY KEY, article TEXT NOT NULL, packs INTEGER NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
