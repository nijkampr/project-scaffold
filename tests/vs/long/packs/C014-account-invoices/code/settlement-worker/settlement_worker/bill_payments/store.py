"""The store of bill payments."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS inbox (
    file TEXT NOT NULL, line INTEGER NOT NULL, ref TEXT NOT NULL, account TEXT NOT NULL, cents INTEGER NOT NULL,
    text TEXT NOT NULL, day TEXT NOT NULL, PRIMARY KEY (file, line));
CREATE TABLE IF NOT EXISTS open_items (invoice TEXT PRIMARY KEY, account TEXT NOT NULL, cents INTEGER NOT NULL,
    sent_on TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS payments (
    id TEXT PRIMARY KEY, ref TEXT UNIQUE, file TEXT NOT NULL, line INTEGER NOT NULL, account TEXT NOT NULL,
    cents INTEGER NOT NULL, text TEXT NOT NULL, day TEXT NOT NULL, state TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS allocations (
    id TEXT PRIMARY KEY, payment TEXT NOT NULL, invoice TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS allocations_of_an_invoice ON allocations (invoice);
CREATE TABLE IF NOT EXISTS fees (
    id TEXT PRIMARY KEY, invoice TEXT NOT NULL, account TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL,
    state TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS fee_credits (fee TEXT PRIMARY KEY, cents INTEGER NOT NULL, day TEXT NOT NULL, who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM " + table).fetchone()[0])
