"""The store of the bag levy."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS packs (
    order_no TEXT NOT NULL, hall TEXT NOT NULL, kind TEXT NOT NULL, bags INTEGER NOT NULL, bench_day TEXT NOT NULL,
    delivered INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (order_no, hall, kind));
CREATE INDEX IF NOT EXISTS packs_of_a_day ON packs (bench_day);
CREATE TABLE IF NOT EXISTS days (day TEXT PRIMARY KEY, bags INTEGER NOT NULL, cents INTEGER NOT NULL, sent_on TEXT);
CREATE TABLE IF NOT EXISTS amendments (
    id TEXT PRIMARY KEY, day TEXT NOT NULL REFERENCES days (day), bags INTEGER NOT NULL, cents INTEGER NOT NULL,
    made_on TEXT NOT NULL, sent_on TEXT);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
