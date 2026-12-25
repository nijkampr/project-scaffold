"""The store of the estimates for goods sold by weight."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS lines (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, shop TEXT NOT NULL, product TEXT NOT NULL, price INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS estimates (
    line TEXT NOT NULL REFERENCES lines (id), grams INTEGER NOT NULL, cents INTEGER NOT NULL, at TEXT NOT NULL,
    PRIMARY KEY (line, at));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_line(conn):
    return "WL-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM lines").fetchone()[0]
