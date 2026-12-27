"""The store of the surcharge of Saturdays."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS passes (
    id TEXT NOT NULL, holder TEXT NOT NULL, from_day TEXT NOT NULL, until_day TEXT NOT NULL, bought_at TEXT NOT NULL,
    PRIMARY KEY (id, from_day));
CREATE TABLE IF NOT EXISTS household (member TEXT PRIMARY KEY, pass_id TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY, member TEXT NOT NULL, placed_at TEXT NOT NULL, day TEXT NOT NULL, state TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS surcharges (order_no TEXT PRIMARY KEY, cents INTEGER NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
