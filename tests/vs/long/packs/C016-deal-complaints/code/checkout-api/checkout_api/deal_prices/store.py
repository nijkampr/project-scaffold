"""The store of deal_prices."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (sku TEXT PRIMARY KEY, cents INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS deals (
    id TEXT PRIMARY KEY, sku TEXT NOT NULL, kind TEXT NOT NULL, percent INTEGER, buy INTEGER, pay INTEGER,
    first_day TEXT NOT NULL, last_day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS orders (
    order_no TEXT PRIMARY KEY, shop TEXT NOT NULL, placed_at TEXT NOT NULL, delivery_day TEXT NOT NULL, state TEXT NOT NULL,
    paid_cents INTEGER, charged_on TEXT);
CREATE TABLE IF NOT EXISTS lines (
    order_no TEXT NOT NULL REFERENCES orders (order_no), sku TEXT NOT NULL, units INTEGER NOT NULL,
    each_cents INTEGER NOT NULL, discount_cents INTEGER NOT NULL, deal TEXT, PRIMARY KEY (order_no, sku));
CREATE TABLE IF NOT EXISTS credits (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL REFERENCES orders (order_no), cents INTEGER NOT NULL, why TEXT NOT NULL,
    day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
