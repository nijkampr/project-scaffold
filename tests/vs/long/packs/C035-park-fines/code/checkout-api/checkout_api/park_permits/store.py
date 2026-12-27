"""The store of the permits and the objections."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS permits (
    id TEXT PRIMARY KEY, town TEXT NOT NULL, plate TEXT NOT NULL, from_day TEXT NOT NULL, to_day TEXT NOT NULL,
    open_at TEXT NOT NULL, close_at TEXT NOT NULL, state TEXT NOT NULL, decided_on TEXT, entered_on TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS seen (
    notice TEXT PRIMARY KEY, town TEXT NOT NULL, plate TEXT NOT NULL, at TEXT NOT NULL, came_on TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS checks (notice TEXT PRIMARY KEY, permit TEXT NOT NULL, checked_on TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS contests (
    id TEXT PRIMARY KEY, notice TEXT NOT NULL, permit TEXT NOT NULL, state TEXT NOT NULL, made_on TEXT NOT NULL, sent_on TEXT);
CREATE TABLE IF NOT EXISTS retractions (contest TEXT PRIMARY KEY, day TEXT NOT NULL, who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, ?) AS INTEGER)), 0) + 1 FROM " + table, (len(prefix) + 2,)).fetchone()[0])
