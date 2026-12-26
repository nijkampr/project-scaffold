"""The store of the settlements of weighed goods."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS lines (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, shop TEXT NOT NULL, product TEXT NOT NULL, price INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS estimates (
    line TEXT NOT NULL REFERENCES lines (id), grams INTEGER NOT NULL, cents INTEGER NOT NULL, at TEXT NOT NULL,
    PRIMARY KEY (line, at));
CREATE TABLE IF NOT EXISTS readings (
    msg TEXT PRIMARY KEY, line TEXT NOT NULL, order_no TEXT NOT NULL, hall TEXT NOT NULL, scale INTEGER NOT NULL,
    grams INTEGER NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS readings_of_a_line ON readings (line);
CREATE TABLE IF NOT EXISTS settlements (
    id TEXT PRIMARY KEY, line TEXT NOT NULL REFERENCES lines (id), order_no TEXT NOT NULL, shop TEXT NOT NULL,
    grams INTEGER NOT NULL, cents INTEGER NOT NULL, state TEXT NOT NULL, made_on TEXT NOT NULL, done_on TEXT,
    corrects TEXT REFERENCES settlements (id));
CREATE INDEX IF NOT EXISTS settlements_of_a_line ON settlements (line);
CREATE TABLE IF NOT EXISTS write_offs (
    settlement TEXT PRIMARY KEY REFERENCES settlements (id), cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS by_hand (
    line TEXT PRIMARY KEY REFERENCES lines (id), cents INTEGER NOT NULL, who TEXT NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "WS-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM settlements").fetchone()[0]
