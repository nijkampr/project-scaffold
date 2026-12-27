"""The store of the zone passes."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS vans (plate TEXT PRIMARY KEY, carrier TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS passes (
    id TEXT PRIMARY KEY, plate TEXT NOT NULL, town TEXT NOT NULL, day TEXT NOT NULL, cents INTEGER NOT NULL,
    driven_by TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS charges (
    id TEXT PRIMARY KEY, pass TEXT NOT NULL, carrier TEXT NOT NULL, cents INTEGER NOT NULL, made_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, ?) AS INTEGER)), 0) + 1 FROM " + table, (len(prefix) + 2,)).fetchone()[0])
