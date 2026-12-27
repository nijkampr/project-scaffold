"""The store of deposit scheme."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS counts (
    id TEXT PRIMARY KEY, depot TEXT NOT NULL, kind TEXT NOT NULL, containers INTEGER NOT NULL, day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS counts_of_a_day ON counts (day, kind);
CREATE TABLE IF NOT EXISTS claims (
    id TEXT PRIMARY KEY, day TEXT NOT NULL, kind TEXT NOT NULL, containers INTEGER NOT NULL, cents INTEGER NOT NULL,
    state TEXT NOT NULL, made_on TEXT NOT NULL, sent_on TEXT, corrects TEXT REFERENCES claims (id));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "RC-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM claims").fetchone()[0]
