"""The store of refer invites."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    id TEXT PRIMARY KEY, postcode TEXT NOT NULL, house TEXT NOT NULL, since TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS codes (code TEXT PRIMARY KEY, account TEXT NOT NULL REFERENCES accounts (id));
CREATE TABLE IF NOT EXISTS invites (
    id TEXT PRIMARY KEY, code TEXT NOT NULL REFERENCES codes (code), inviter TEXT NOT NULL REFERENCES accounts (id),
    friend TEXT NOT NULL UNIQUE REFERENCES accounts (id), made_on TEXT NOT NULL, state TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
