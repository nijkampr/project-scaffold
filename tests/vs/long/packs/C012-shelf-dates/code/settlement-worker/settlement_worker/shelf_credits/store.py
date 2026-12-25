"""The store of money back for a date that is too near."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS parcels (parcel TEXT PRIMARY KEY, order_no TEXT NOT NULL, hall TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS doors (
    msg TEXT PRIMARY KEY, parcel TEXT NOT NULL, order_no TEXT NOT NULL, result TEXT NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS doors_of_a_parcel ON doors (parcel);
CREATE TABLE IF NOT EXISTS drops (parcel TEXT PRIMARY KEY, order_no TEXT NOT NULL, day TEXT NOT NULL, msg TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS credits (
    id TEXT PRIMARY KEY, order_no TEXT NOT NULL, parcel TEXT NOT NULL, hall TEXT NOT NULL, cents INTEGER NOT NULL,
    state TEXT NOT NULL, made_on TEXT NOT NULL, sent_on TEXT, corrects TEXT REFERENCES credits (id));
CREATE INDEX IF NOT EXISTS credits_of_a_parcel ON credits (parcel);
CREATE TABLE IF NOT EXISTS write_offs (
    credit TEXT PRIMARY KEY REFERENCES credits (id), cents INTEGER NOT NULL, day TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS by_hand (line TEXT PRIMARY KEY, cents INTEGER NOT NULL, who TEXT NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "SC-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM credits").fetchone()[0]
