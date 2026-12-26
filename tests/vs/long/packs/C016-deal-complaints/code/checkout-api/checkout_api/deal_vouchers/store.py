"""The store of deal_vouchers."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS vouchers (
    code TEXT PRIMARY KEY, cents INTEGER NOT NULL, state TEXT NOT NULL, order_no TEXT, used_at TEXT);
CREATE TABLE IF NOT EXISTS orders (
    order_no TEXT PRIMARY KEY, code TEXT NOT NULL, goods_cents INTEGER NOT NULL, cents INTEGER NOT NULL,
    asked_at TEXT NOT NULL, state TEXT NOT NULL, delivery_day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS credits (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL REFERENCES orders (order_no), cents INTEGER NOT NULL, why TEXT NOT NULL,
    day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
