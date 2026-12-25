"""The store of bill invoices."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (id TEXT PRIMARY KEY, invoice_day INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS lines (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, account TEXT NOT NULL, product TEXT NOT NULL, qty INTEGER NOT NULL,
    cents_each INTEGER NOT NULL, delivered_on TEXT NOT NULL, kind TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS lines_of_an_account ON lines (account, delivered_on);
CREATE TABLE IF NOT EXISTS invoices (
    id TEXT PRIMARY KEY, account TEXT NOT NULL, kind TEXT NOT NULL, since_day TEXT NOT NULL, upto_day TEXT NOT NULL,
    cents INTEGER NOT NULL, issued_on TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS invoices_of_an_account ON invoices (account);
CREATE TABLE IF NOT EXISTS invoice_lines (invoice TEXT NOT NULL, line TEXT NOT NULL, cents INTEGER NOT NULL,
    PRIMARY KEY (invoice, line));
CREATE INDEX IF NOT EXISTS invoices_of_a_line ON invoice_lines (line);
CREATE TABLE IF NOT EXISTS adjustments (
    id TEXT PRIMARY KEY, account TEXT NOT NULL, line TEXT, cents INTEGER NOT NULL, day TEXT NOT NULL, who TEXT NOT NULL,
    invoice TEXT);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "INV-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 5) AS INTEGER)), 0) + 1 FROM invoices").fetchone()[0]
