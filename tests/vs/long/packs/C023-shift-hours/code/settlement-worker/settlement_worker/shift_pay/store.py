"""The store of the driver pay."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS rates (carrier TEXT NOT NULL, cents_hour INTEGER NOT NULL,
    entered TEXT NOT NULL, PRIMARY KEY (carrier));
CREATE TABLE IF NOT EXISTS lines (
    id TEXT PRIMARY KEY, driver TEXT NOT NULL, carrier TEXT NOT NULL, day TEXT NOT NULL, from_at TEXT NOT NULL,
    to_at TEXT NOT NULL, minutes INTEGER NOT NULL, cents INTEGER NOT NULL, state TEXT NOT NULL, made_on TEXT NOT NULL,
    sent_on TEXT, corrects TEXT REFERENCES lines (id));
CREATE INDEX IF NOT EXISTS lines_of_a_driver ON lines (driver, from_at);
CREATE TABLE IF NOT EXISTS meals (
    id TEXT PRIMARY KEY, driver TEXT NOT NULL, carrier TEXT NOT NULL, day TEXT NOT NULL, from_at TEXT NOT NULL,
    cents INTEGER NOT NULL, state TEXT NOT NULL, made_on TEXT NOT NULL, sent_on TEXT);
CREATE TABLE IF NOT EXISTS by_hand (
    driver TEXT NOT NULL, from_at TEXT NOT NULL, to_at TEXT NOT NULL, cents INTEGER NOT NULL, who TEXT NOT NULL,
    day TEXT NOT NULL, PRIMARY KEY (driver, from_at));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM %s" % table).fetchone()[0])


def stints(path):
    """The store of the clocks, to read."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn
