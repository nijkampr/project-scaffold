"""The store of what the scanners said when the fresh lines were picked."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS lots (
    lot TEXT PRIMARY KEY, product TEXT NOT NULL, hall TEXT NOT NULL, bb TEXT NOT NULL, packs INTEGER NOT NULL,
    day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS scans (
    id TEXT PRIMARY KEY, msg TEXT NOT NULL, line TEXT NOT NULL, parcel TEXT NOT NULL,
    lot TEXT NOT NULL REFERENCES lots (lot), packs INTEGER NOT NULL, bb TEXT NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS scans_of_a_line ON scans (line);
CREATE INDEX IF NOT EXISTS scans_of_a_parcel ON scans (parcel);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "PK-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM scans").fetchone()[0]
