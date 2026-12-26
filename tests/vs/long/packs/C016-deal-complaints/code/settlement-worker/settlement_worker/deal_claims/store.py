"""The store of deal_claims."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS shops (shop TEXT PRIMARY KEY, hall TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS shares (deal TEXT NOT NULL, hall TEXT NOT NULL, cents INTEGER NOT NULL, PRIMARY KEY (deal, hall));
CREATE TABLE IF NOT EXISTS lines (
    order_no TEXT NOT NULL, sku TEXT NOT NULL, deal TEXT NOT NULL, units INTEGER NOT NULL, shop TEXT NOT NULL,
    day TEXT NOT NULL, PRIMARY KEY (order_no, sku));
CREATE TABLE IF NOT EXISTS claims (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, sku TEXT NOT NULL, deal TEXT NOT NULL, hall TEXT NOT NULL,
    cents INTEGER NOT NULL, state TEXT NOT NULL, made_on TEXT NOT NULL, sent_on TEXT, corrects TEXT REFERENCES claims (id));
CREATE INDEX IF NOT EXISTS claims_of_a_line ON claims (order_no, sku);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "CL-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM claims").fetchone()[0]
