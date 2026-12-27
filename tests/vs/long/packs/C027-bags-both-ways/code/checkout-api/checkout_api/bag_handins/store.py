"""The store of the hand-ins."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS handins (
    msg TEXT PRIMARY KEY, device TEXT NOT NULL, order_no TEXT NOT NULL, customer TEXT NOT NULL, cool INTEGER NOT NULL,
    day TEXT NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS handins_of_a_customer ON handins (customer);
CREATE TABLE IF NOT EXISTS voids (msg TEXT PRIMARY KEY REFERENCES handins (msg), same_as TEXT NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
