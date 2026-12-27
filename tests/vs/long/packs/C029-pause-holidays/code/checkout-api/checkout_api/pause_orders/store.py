"""The store of pause_orders."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS standing (customer TEXT PRIMARY KEY, shop TEXT NOT NULL, hall TEXT NOT NULL,
    weekday INTEGER NOT NULL, hour INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS basket (customer TEXT NOT NULL, sku TEXT NOT NULL, qty INTEGER NOT NULL,
    PRIMARY KEY (customer, sku));
CREATE TABLE IF NOT EXISTS orders (id TEXT PRIMARY KEY, customer TEXT NOT NULL, day TEXT NOT NULL, state TEXT NOT NULL,
    made TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS orders_day ON orders (day, customer);
CREATE TABLE IF NOT EXISTS vouchers (id TEXT PRIMARY KEY, customer TEXT NOT NULL, day TEXT NOT NULL,
    cents INTEGER NOT NULL, made TEXT NOT NULL, who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
