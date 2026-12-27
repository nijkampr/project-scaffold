"""The store of the meal box credits."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (sku TEXT PRIMARY KEY, name TEXT NOT NULL, shelf_cents INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS recipe (
    box TEXT NOT NULL, portions INTEGER NOT NULL, sku TEXT NOT NULL, packs INTEGER NOT NULL, from_day TEXT NOT NULL,
    until_day TEXT, PRIMARY KEY (box, portions, sku, from_day));
CREATE TABLE IF NOT EXISTS misses (
    order_id TEXT NOT NULL, name TEXT NOT NULL, sku TEXT, packs INTEGER NOT NULL, box TEXT NOT NULL,
    portions INTEGER NOT NULL, day TEXT NOT NULL, PRIMARY KEY (order_id, name));
CREATE TABLE IF NOT EXISTS credits (
    id TEXT PRIMARY KEY, order_id TEXT NOT NULL, name TEXT NOT NULL, cents INTEGER NOT NULL, state TEXT NOT NULL,
    made_on TEXT NOT NULL, who TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS credits_of_a_miss ON credits (order_id, name);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def add(conn, order, name, cents, day, who="run"):
    ident = "MC-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM credits").fetchone()[0]
    conn.execute("INSERT INTO credits VALUES (?, ?, ?, ?, 'open', ?, ?)", (ident, order, name, cents, day, who))
    return ident
