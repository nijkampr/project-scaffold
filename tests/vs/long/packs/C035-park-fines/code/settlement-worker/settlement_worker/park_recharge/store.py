"""The store of the charges."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS vans (plate TEXT PRIMARY KEY, carrier TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS fines (
    id TEXT PRIMARY KEY, town TEXT NOT NULL, plate TEXT NOT NULL, at TEXT NOT NULL, cents INTEGER NOT NULL,
    came_on TEXT NOT NULL, driven_by TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS charges (
    id TEXT PRIMARY KEY, fine TEXT NOT NULL, carrier TEXT NOT NULL, cents INTEGER NOT NULL, fee INTEGER NOT NULL,
    made_on TEXT NOT NULL, state TEXT NOT NULL, billed_on TEXT);
CREATE TABLE IF NOT EXISTS credits (charge TEXT PRIMARY KEY, cents INTEGER NOT NULL, day TEXT NOT NULL, who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, ?) AS INTEGER)), 0) + 1 FROM " + table, (len(prefix) + 2,)).fetchone()[0])
