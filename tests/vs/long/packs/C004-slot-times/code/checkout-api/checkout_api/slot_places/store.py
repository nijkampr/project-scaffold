"""The store of the places of the halls."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS zones (zone TEXT PRIMARY KEY, hall TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS messages (
    seq INTEGER PRIMARY KEY, kind TEXT NOT NULL, booking TEXT NOT NULL, zone TEXT NOT NULL, day TEXT NOT NULL,
    hour INTEGER NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS taken (
    hall TEXT NOT NULL, day TEXT NOT NULL, hour INTEGER NOT NULL, places INTEGER NOT NULL,
    PRIMARY KEY (hall, day, hour));
CREATE TABLE IF NOT EXISTS position (name TEXT PRIMARY KEY, value INTEGER NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def position(conn):
    row = conn.execute("SELECT value FROM position WHERE name = 'run'").fetchone()
    return row["value"] if row else 0


def move_position(conn, value):
    conn.execute("INSERT OR REPLACE INTO position VALUES ('run', ?)", (value,))
