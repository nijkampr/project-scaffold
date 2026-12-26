"""The store of the visits."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS rounds (id TEXT PRIMARY KEY, day TEXT NOT NULL, van TEXT NOT NULL, leaves TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS rounds_of_a_van ON rounds (van, day);
CREATE TABLE IF NOT EXISTS stops (
    id TEXT PRIMARY KEY, round TEXT NOT NULL REFERENCES rounds (id), order_no TEXT NOT NULL, state TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS stops_of_an_order ON stops (order_no);
CREATE TABLE IF NOT EXISTS visits (
    msg TEXT PRIMARY KEY, stop TEXT NOT NULL REFERENCES stops (id), round TEXT NOT NULL REFERENCES rounds (id),
    result TEXT NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS visits_of_a_stop ON visits (stop);
CREATE TABLE IF NOT EXISTS follow_ups (
    stop TEXT PRIMARY KEY REFERENCES stops (id), order_no TEXT NOT NULL, kind TEXT NOT NULL, day TEXT NOT NULL,
    made_on TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS settled (order_no TEXT PRIMARY KEY, who TEXT NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
