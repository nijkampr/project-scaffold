"""The articles and what goes in each van."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
    sku TEXT PRIMARY KEY, name TEXT NOT NULL, aisle TEXT NOT NULL, min_age INTEGER, cents INTEGER NOT NULL,
    contents INTEGER NOT NULL, unit TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS drops (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, customer TEXT NOT NULL, hall TEXT NOT NULL, round TEXT NOT NULL,
    door TEXT NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS items (
    drop_id TEXT NOT NULL REFERENCES drops (id), sku TEXT NOT NULL REFERENCES articles (sku), qty INTEGER NOT NULL,
    PRIMARY KEY (drop_id, sku));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
