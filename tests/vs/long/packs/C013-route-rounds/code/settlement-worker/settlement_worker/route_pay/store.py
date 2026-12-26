"""The store of the carriers' pay."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS vans (van TEXT PRIMARY KEY, carrier TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS rounds (id TEXT PRIMARY KEY, day TEXT NOT NULL, van TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS visits (
    msg TEXT PRIMARY KEY, stop TEXT NOT NULL, round TEXT NOT NULL, result TEXT NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS visits_of_a_round ON visits (round);
CREATE TABLE IF NOT EXISTS readings (
    id TEXT PRIMARY KEY, round TEXT NOT NULL, km INTEGER NOT NULL, source TEXT NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS readings_of_a_round ON readings (round);
CREATE TABLE IF NOT EXISTS lines (
    id TEXT PRIMARY KEY, round TEXT NOT NULL REFERENCES rounds (id), carrier TEXT NOT NULL, day TEXT NOT NULL,
    stops INTEGER NOT NULL, km INTEGER NOT NULL, cents INTEGER NOT NULL, state TEXT NOT NULL, made_on TEXT NOT NULL,
    sent_on TEXT, corrects TEXT REFERENCES lines (id));
CREATE INDEX IF NOT EXISTS lines_of_a_round ON lines (round);
CREATE TABLE IF NOT EXISTS by_hand (
    round TEXT PRIMARY KEY REFERENCES rounds (id), cents INTEGER NOT NULL, who TEXT NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
