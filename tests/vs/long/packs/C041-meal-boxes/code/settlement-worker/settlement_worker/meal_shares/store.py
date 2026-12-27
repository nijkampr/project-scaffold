"""The store of the supplier shares."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (sku TEXT PRIMARY KEY, name TEXT NOT NULL, supplier TEXT NOT NULL,
    cost_cents INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS recipe (
    box TEXT NOT NULL, portions INTEGER NOT NULL, sku TEXT NOT NULL, packs INTEGER NOT NULL, from_day TEXT NOT NULL,
    until_day TEXT, PRIMARY KEY (box, portions, sku, from_day));
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY, box TEXT NOT NULL, portions INTEGER NOT NULL, day TEXT NOT NULL, state TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS share_orders_of_a_day ON orders (day);
CREATE TABLE IF NOT EXISTS shares (
    id TEXT PRIMARY KEY, order_id TEXT NOT NULL, sku TEXT NOT NULL, supplier TEXT NOT NULL, cents INTEGER NOT NULL,
    kind TEXT NOT NULL, made_on TEXT NOT NULL, corrects TEXT REFERENCES shares (id));
CREATE INDEX IF NOT EXISTS shares_of_an_order ON shares (order_id, sku);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def add(conn, order, sku, supplier, cents, kind, made_on, corrects=None):
    ident = "SH-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM shares").fetchone()[0]
    conn.execute("INSERT INTO shares VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                 (ident, order, sku, supplier, cents, kind, made_on, corrects))
    return ident
