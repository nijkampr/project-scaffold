"""The store of the checkout of delivery fees."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS periods (
    pass_id TEXT NOT NULL, holder TEXT NOT NULL, plan TEXT NOT NULL, from_day TEXT NOT NULL, until_day TEXT NOT NULL,
    bought_at TEXT NOT NULL, PRIMARY KEY (pass_id, from_day));
CREATE INDEX IF NOT EXISTS periods_of_a_holder ON periods (holder);
CREATE TABLE IF NOT EXISTS household (member TEXT PRIMARY KEY, pass_id TEXT NOT NULL, since TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY, member TEXT NOT NULL, shop TEXT NOT NULL, placed_at TEXT NOT NULL, day TEXT NOT NULL,
    goods_cents INTEGER NOT NULL, fee_cents INTEGER NOT NULL, pass_id TEXT, state TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS orders_of_a_member ON orders (member);
CREATE TABLE IF NOT EXISTS givebacks (
    order_no TEXT PRIMARY KEY, cents INTEGER NOT NULL, day TEXT NOT NULL, state TEXT NOT NULL, who TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS notes (order_no TEXT PRIMARY KEY, member TEXT NOT NULL, day TEXT NOT NULL);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
