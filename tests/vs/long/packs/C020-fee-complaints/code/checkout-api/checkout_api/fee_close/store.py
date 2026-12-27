"""The store of fee_close."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    order_no TEXT PRIMARY KEY, customer TEXT NOT NULL, kind TEXT NOT NULL, day TEXT NOT NULL,
    goods INTEGER NOT NULL, off INTEGER NOT NULL DEFAULT 0, state TEXT NOT NULL DEFAULT 'open', placed_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS quotes (
    order_no TEXT PRIMARY KEY, goods INTEGER NOT NULL, off INTEGER NOT NULL, cents INTEGER NOT NULL,
    free_from INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS fees (
    order_no TEXT PRIMARY KEY, cents INTEGER NOT NULL, waiver TEXT, closed_on TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS waivers (
    id TEXT PRIMARY KEY, customer TEXT NOT NULL, why TEXT NOT NULL, given_on TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'open', used_for TEXT);
CREATE INDEX IF NOT EXISTS waivers_of_a_customer ON waivers (customer);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
