"""The store of the extensions."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS walls (wall TEXT PRIMARY KEY, supplier TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS parcels (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, wall TEXT NOT NULL REFERENCES walls (wall), until TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS extensions (
    id TEXT PRIMARY KEY, parcel TEXT NOT NULL REFERENCES parcels (id), until TEXT NOT NULL, who TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS pushes (
    id TEXT PRIMARY KEY, parcel TEXT NOT NULL, wall TEXT NOT NULL, until TEXT NOT NULL, sent_at TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
