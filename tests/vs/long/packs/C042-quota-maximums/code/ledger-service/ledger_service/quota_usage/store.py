"""The store of the counts."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS facts (
    order_no TEXT NOT NULL, hall TEXT NOT NULL, postcode TEXT NOT NULL, house TEXT NOT NULL, addition TEXT NOT NULL,
    product TEXT NOT NULL, units INTEGER NOT NULL, day TEXT NOT NULL, PRIMARY KEY (order_no, product));
CREATE TABLE IF NOT EXISTS counts (
    day TEXT NOT NULL, hall TEXT NOT NULL, product TEXT NOT NULL, units INTEGER NOT NULL, buildings INTEGER NOT NULL,
    PRIMARY KEY (day, hall, product));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
