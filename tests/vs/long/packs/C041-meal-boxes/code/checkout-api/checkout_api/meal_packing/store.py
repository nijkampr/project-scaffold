"""The store of the meal box packing."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (sku TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS recipe (
    box TEXT NOT NULL, portions INTEGER NOT NULL, sku TEXT NOT NULL, packs INTEGER NOT NULL, from_day TEXT NOT NULL,
    until_day TEXT, PRIMARY KEY (box, portions, sku, from_day));
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY, box TEXT NOT NULL, portions INTEGER NOT NULL, day TEXT NOT NULL, state TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS picks (
    order_id TEXT NOT NULL, sku TEXT NOT NULL, packs INTEGER NOT NULL, day TEXT NOT NULL, PRIMARY KEY (order_id, sku));
CREATE TABLE IF NOT EXISTS moves (
    id TEXT PRIMARY KEY, sku TEXT NOT NULL, at TEXT NOT NULL, packs INTEGER NOT NULL, why TEXT NOT NULL, ref TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS moves_of_a_sku ON moves (sku);
CREATE TABLE IF NOT EXISTS missing (
    order_id TEXT NOT NULL, sku TEXT NOT NULL, name TEXT NOT NULL, day TEXT NOT NULL, PRIMARY KEY (order_id, sku));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def move(conn, sku, at, packs, why, ref):
    ident = "MV-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM moves").fetchone()[0]
    conn.execute("INSERT INTO moves VALUES (?, ?, ?, ?, ?, ?)", (ident, sku, at, packs, why, ref))
    return ident


def level(conn, sku):
    return conn.execute("SELECT COALESCE(SUM(packs), 0) FROM moves WHERE sku = ?", (sku,)).fetchone()[0]
