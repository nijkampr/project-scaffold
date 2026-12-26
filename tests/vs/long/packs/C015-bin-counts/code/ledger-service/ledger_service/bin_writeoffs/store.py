"""The store of the losses and finds."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS prices (sku TEXT PRIMARY KEY, shop TEXT NOT NULL, cents INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS places (hall TEXT NOT NULL, bin TEXT NOT NULL, sku TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS incoming (
    line TEXT PRIMARY KEY, round TEXT NOT NULL, hall TEXT NOT NULL, bin TEXT NOT NULL, sku TEXT NOT NULL,
    diff INTEGER NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS entries (
    id TEXT PRIMARY KEY, shop TEXT NOT NULL, line TEXT NOT NULL, kind TEXT NOT NULL, pieces INTEGER NOT NULL,
    cents INTEGER NOT NULL, day TEXT NOT NULL, who TEXT NOT NULL DEFAULT 'night', corrects TEXT);
CREATE INDEX IF NOT EXISTS entries_of_a_line ON entries (line);
CREATE TABLE IF NOT EXISTS statements (id TEXT PRIMARY KEY, shop TEXT NOT NULL, week TEXT NOT NULL, cents INTEGER NOT NULL,
    sent_on TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
