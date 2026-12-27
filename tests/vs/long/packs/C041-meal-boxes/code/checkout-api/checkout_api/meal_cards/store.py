"""The store of the allergen cards."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (sku TEXT PRIMARY KEY, name TEXT NOT NULL, allergen TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS recipe (
    box TEXT NOT NULL, portions INTEGER NOT NULL, sku TEXT NOT NULL, packs INTEGER NOT NULL, from_day TEXT NOT NULL,
    until_day TEXT, PRIMARY KEY (box, portions, sku, from_day));
CREATE TABLE IF NOT EXISTS cards (box TEXT NOT NULL, sku TEXT NOT NULL, allergen TEXT NOT NULL, PRIMARY KEY (box, sku));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
