"""The store of the notices and of the vans the rounds had."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS vans (plate TEXT PRIMARY KEY, carrier TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS uses (
    id TEXT PRIMARY KEY, round TEXT NOT NULL, day TEXT NOT NULL, plate TEXT NOT NULL, carrier TEXT NOT NULL,
    from_at TEXT NOT NULL, left_at TEXT, to_at TEXT);
CREATE INDEX IF NOT EXISTS uses_of_a_day ON uses (day, round);
CREATE INDEX IF NOT EXISTS uses_of_a_van ON uses (plate, from_at);
CREATE TABLE IF NOT EXISTS notices (
    id TEXT PRIMARY KEY, town TEXT NOT NULL, ref TEXT NOT NULL, plate TEXT NOT NULL, at TEXT NOT NULL, cents INTEGER NOT NULL,
    lower INTEGER NOT NULL, dated TEXT NOT NULL, came_on TEXT NOT NULL, use_id TEXT, carrier TEXT, matched_on TEXT);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, ?) AS INTEGER)), 0) + 1 FROM " + table, (len(prefix) + 2,)).fetchone()[0])
