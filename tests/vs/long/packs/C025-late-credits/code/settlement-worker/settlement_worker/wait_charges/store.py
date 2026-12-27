"""The store of the charges of the carriers."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS lates (
    drop_id TEXT PRIMARY KEY, order_no TEXT NOT NULL, carrier TEXT NOT NULL, hall TEXT NOT NULL, route TEXT NOT NULL,
    day TEXT NOT NULL, minutes INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS charges (
    id TEXT PRIMARY KEY, drop_id TEXT NOT NULL, carrier TEXT NOT NULL, day TEXT NOT NULL, cents INTEGER NOT NULL,
    state TEXT NOT NULL, made_on TEXT NOT NULL, invoiced_on TEXT);
CREATE INDEX IF NOT EXISTS charges_of_a_drop ON charges (drop_id);
CREATE TABLE IF NOT EXISTS notes (
    charge TEXT PRIMARY KEY, cents INTEGER NOT NULL, day TEXT NOT NULL, who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    number = conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 1000) + 1 FROM charges").fetchone()[0]
    return "HC-%d" % number
