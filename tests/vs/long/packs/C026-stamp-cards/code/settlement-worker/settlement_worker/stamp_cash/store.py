"""The store of the cards that are paid out in money."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS cards (
    id TEXT PRIMARY KEY, account TEXT NOT NULL, stamps INTEGER NOT NULL, full_on TEXT);
CREATE TABLE IF NOT EXISTS used (
    card TEXT NOT NULL, payout TEXT NOT NULL, order_no TEXT NOT NULL, day TEXT NOT NULL, back TEXT,
    PRIMARY KEY (card, payout));
CREATE TABLE IF NOT EXISTS requests (
    id TEXT PRIMARY KEY, card TEXT NOT NULL, account TEXT NOT NULL, asked_on TEXT NOT NULL, state TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS payments (
    id TEXT PRIMARY KEY, request TEXT NOT NULL REFERENCES requests (id), card TEXT NOT NULL, cents INTEGER NOT NULL,
    day TEXT NOT NULL, state TEXT NOT NULL, sent_on TEXT);
CREATE TABLE IF NOT EXISTS recoveries (
    payment TEXT PRIMARY KEY REFERENCES payments (id), cents INTEGER NOT NULL, day TEXT NOT NULL, state TEXT NOT NULL,
    who TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
