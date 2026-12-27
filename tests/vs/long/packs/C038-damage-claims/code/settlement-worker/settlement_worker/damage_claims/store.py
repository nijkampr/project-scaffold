"""The store of the claims on the carriers, with the contracts they go by."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS contracts (
    carrier TEXT NOT NULL, from_day TEXT NOT NULL, cap_cents INTEGER NOT NULL, PRIMARY KEY (carrier, from_day));
CREATE TABLE IF NOT EXISTS damages (
    report TEXT PRIMARY KEY, order_no TEXT NOT NULL, carrier TEXT NOT NULL, delivered_day TEXT NOT NULL,
    value_cents INTEGER NOT NULL, in_time INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS claims (
    id TEXT PRIMARY KEY, report TEXT NOT NULL REFERENCES damages (report), carrier TEXT NOT NULL, cents INTEGER NOT NULL,
    day TEXT NOT NULL, state TEXT NOT NULL, sent_on TEXT, corrects TEXT REFERENCES claims (id), who TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS claims_of_a_report ON claims (report);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "DC-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM claims").fetchone()[0]
