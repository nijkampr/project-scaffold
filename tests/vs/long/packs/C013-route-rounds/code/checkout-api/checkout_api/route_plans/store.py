"""The store of the plans."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS rounds (
    id TEXT PRIMARY KEY, day TEXT NOT NULL, van TEXT NOT NULL, driver TEXT NOT NULL, leaves TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS stops (
    id TEXT PRIMARY KEY, round TEXT NOT NULL REFERENCES rounds (id), seq INTEGER NOT NULL, order_no TEXT NOT NULL,
    shop TEXT NOT NULL, leg_minutes INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS stops_of_a_round ON stops (round, seq);
CREATE TABLE IF NOT EXISTS breaks (
    round TEXT PRIMARY KEY REFERENCES rounds (id), after_seq INTEGER NOT NULL, minutes INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS rest_owed (
    driver TEXT NOT NULL, day TEXT NOT NULL, minutes INTEGER NOT NULL, noted_on TEXT NOT NULL, PRIMARY KEY (driver, day));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
