"""The store of the meal box forecast."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS recipe (
    box TEXT NOT NULL, portions INTEGER NOT NULL, sku TEXT NOT NULL, packs INTEGER NOT NULL, from_day TEXT NOT NULL,
    until_day TEXT, PRIMARY KEY (box, portions, sku, from_day));
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY, box TEXT NOT NULL, portions INTEGER NOT NULL, day TEXT NOT NULL, state TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS forecast_orders_of_a_day ON orders (day);
CREATE TABLE IF NOT EXISTS forecast (day TEXT NOT NULL, sku TEXT NOT NULL, packs INTEGER NOT NULL, PRIMARY KEY (day, sku));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
