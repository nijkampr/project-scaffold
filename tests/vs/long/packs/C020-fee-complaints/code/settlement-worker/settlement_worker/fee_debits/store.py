"""The store of fee_debits."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS closed (order_no TEXT PRIMARY KEY, customer TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS deliveries (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, part INTEGER NOT NULL, hall TEXT NOT NULL, day TEXT NOT NULL,
    at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS door (order_no TEXT PRIMARY KEY, why TEXT NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS charges (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, delivery TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL,
    state TEXT NOT NULL, collected_on TEXT);
CREATE INDEX IF NOT EXISTS charges_of_an_order ON charges (order_no);
CREATE TABLE IF NOT EXISTS credits (
    id TEXT PRIMARY KEY, charge TEXT NOT NULL REFERENCES charges (id), cents INTEGER NOT NULL, day TEXT NOT NULL,
    why TEXT NOT NULL, who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_charge(conn):
    return "CF-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM charges").fetchone()[0]


def next_credit(conn):
    return "CR-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM credits").fetchone()[0]
