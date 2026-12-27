"""The store of the payments to the towns."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS payables (
    notice TEXT PRIMARY KEY, town TEXT NOT NULL, cents INTEGER NOT NULL, lower INTEGER NOT NULL, dated TEXT NOT NULL,
    came_on TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS payments (
    id TEXT PRIMARY KEY, notice TEXT NOT NULL, cents INTEGER NOT NULL, kind TEXT NOT NULL, state TEXT NOT NULL,
    made_on TEXT NOT NULL, sent_on TEXT);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, ?) AS INTEGER)), 0) + 1 FROM " + table, (len(prefix) + 2,)).fetchone()[0])
