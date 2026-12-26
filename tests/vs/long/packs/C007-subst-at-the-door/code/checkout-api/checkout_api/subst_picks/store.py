"""The store of the substitutions at picking."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS choices (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, rule TEXT NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS choices_of_an_order ON choices (order_no);
CREATE TABLE IF NOT EXISTS picks (
    id TEXT PRIMARY KEY, msg TEXT NOT NULL UNIQUE, order_no TEXT NOT NULL, line INTEGER NOT NULL, hall TEXT NOT NULL,
    article TEXT NOT NULL, supplier TEXT NOT NULL, packs INTEGER NOT NULL, short INTEGER NOT NULL,
    cents_each INTEGER NOT NULL, sub_article TEXT, sub_packs INTEGER NOT NULL, sub_cents_each INTEGER NOT NULL,
    rule TEXT NOT NULL, picked_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS picks_of_an_order ON picks (order_no, line);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    number = conn.execute("SELECT COALESCE(MAX(CAST(substr(id, %d) AS INTEGER)), 0) FROM %s"
                          % (len(prefix) + 2, table)).fetchone()[0]
    return "%s-%d" % (prefix, number + 1)
