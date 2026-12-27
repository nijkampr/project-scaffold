"""The store of what goes to the shelves."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS shops (shop TEXT PRIMARY KEY, vendor TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS changes (
    id TEXT PRIMARY KEY, sku TEXT NOT NULL, name TEXT NOT NULL, per TEXT NOT NULL, cents INTEGER NOT NULL,
    multi INTEGER NOT NULL DEFAULT 1, multi_cents INTEGER, starts TEXT NOT NULL, entered TEXT NOT NULL, state TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS changes_of_goods ON changes (sku, starts);
CREATE TABLE IF NOT EXISTS sends (
    msg TEXT PRIMARY KEY, shop TEXT NOT NULL, sku TEXT NOT NULL, change TEXT NOT NULL, cents INTEGER NOT NULL,
    multi INTEGER NOT NULL, multi_cents INTEGER, show_from TEXT NOT NULL, sent_at TEXT NOT NULL, attempt INTEGER NOT NULL,
    state TEXT NOT NULL, state_at TEXT);
CREATE INDEX IF NOT EXISTS sends_of_a_label ON sends (shop, sku);
CREATE TABLE IF NOT EXISTS labels (
    shop TEXT NOT NULL, sku TEXT NOT NULL, msg TEXT NOT NULL, cents INTEGER NOT NULL, multi INTEGER NOT NULL,
    multi_cents INTEGER, since TEXT NOT NULL, PRIMARY KEY (shop, sku));
CREATE TABLE IF NOT EXISTS queue (
    shop TEXT NOT NULL, sku TEXT NOT NULL, why TEXT NOT NULL, made_on TEXT NOT NULL, PRIMARY KEY (shop, sku));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_msg(conn):
    return "LM-%d" % (conn.execute("SELECT COALESCE(MAX(CAST(substr(msg, 4) AS INTEGER)), 0) FROM sends").fetchone()[0] + 1)
