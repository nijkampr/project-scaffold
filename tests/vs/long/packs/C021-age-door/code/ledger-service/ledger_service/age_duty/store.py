"""What the hall scanned back, the claims and their corrections."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS returned (
    id TEXT PRIMARY KEY, drop_id TEXT NOT NULL, sku TEXT NOT NULL, kind TEXT NOT NULL, qty INTEGER NOT NULL,
    contents INTEGER NOT NULL, unit TEXT NOT NULL DEFAULT 'cl', day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS claims (
    id TEXT PRIMARY KEY, returned TEXT NOT NULL UNIQUE REFERENCES returned (id), drop_id TEXT NOT NULL, cents INTEGER NOT NULL,
    day TEXT NOT NULL, state TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS corrections (
    claim TEXT PRIMARY KEY REFERENCES claims (id), cents INTEGER NOT NULL, day TEXT NOT NULL, who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
