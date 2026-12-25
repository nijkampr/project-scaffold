"""The store of the plan desk."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS members (
    member TEXT PRIMARY KEY, kind TEXT NOT NULL, since TEXT NOT NULL, state TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS changes (
    msg TEXT PRIMARY KEY, member TEXT NOT NULL REFERENCES members (member), kind TEXT NOT NULL, tapped_at TEXT NOT NULL,
    received_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS changes_of_a_member ON changes (member);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
