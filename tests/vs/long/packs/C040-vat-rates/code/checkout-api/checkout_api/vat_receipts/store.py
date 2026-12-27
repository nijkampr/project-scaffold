"""The store of the receipts of the checkout: a row for each line."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS lines (
    id TEXT PRIMARY KEY, receipt TEXT NOT NULL, order_no TEXT NOT NULL, shop TEXT NOT NULL, sku TEXT NOT NULL,
    qty INTEGER NOT NULL, cents INTEGER NOT NULL, percent INTEGER NOT NULL, vat INTEGER NOT NULL, day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS lines_of_a_receipt ON lines (receipt);
CREATE INDEX IF NOT EXISTS lines_of_an_order ON lines (order_no);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
