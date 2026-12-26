"""The store of the points and when they lapsed."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS lots (
    id TEXT PRIMARY KEY, account TEXT NOT NULL, kind TEXT NOT NULL, points INTEGER NOT NULL, used INTEGER NOT NULL,
    day TEXT NOT NULL, added_on TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS lots_by_day ON lots (day);
CREATE TABLE IF NOT EXISTS lapses (
    id TEXT PRIMARY KEY, lot TEXT NOT NULL REFERENCES lots (id), points INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS restores (
    lapse TEXT PRIMARY KEY REFERENCES lapses (id), points INTEGER NOT NULL, day TEXT NOT NULL, who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM " + table).fetchone()[0])
