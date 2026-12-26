"""The store of the claims on suppliers."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
    article TEXT PRIMARY KEY, name TEXT NOT NULL, cost_cents INTEGER NOT NULL, per_case INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS recalls (
    supplier TEXT NOT NULL, number TEXT NOT NULL, article TEXT NOT NULL, counted INTEGER NOT NULL,
    PRIMARY KEY (supplier, number));
CREATE TABLE IF NOT EXISTS counts (
    id TEXT PRIMARY KEY, supplier TEXT NOT NULL, number TEXT NOT NULL, hall TEXT NOT NULL, article TEXT NOT NULL,
    lot TEXT NOT NULL, qty INTEGER NOT NULL, unit TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS claims (
    id TEXT PRIMARY KEY, supplier TEXT NOT NULL, number TEXT NOT NULL, packs INTEGER NOT NULL,
    cents INTEGER NOT NULL, made_on TEXT NOT NULL, UNIQUE (supplier, number));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
