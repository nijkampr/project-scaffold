"""The store of pause_stock."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS holds (customer TEXT NOT NULL, day TEXT NOT NULL, sku TEXT NOT NULL, qty INTEGER NOT NULL,
    PRIMARY KEY (customer, day, sku));
CREATE TABLE IF NOT EXISTS parked (customer TEXT NOT NULL, pause TEXT NOT NULL, sku TEXT NOT NULL, qty INTEGER NOT NULL,
    PRIMARY KEY (customer, pause, sku));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
