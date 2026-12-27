"""Cards that ran out."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS lapses (
    id TEXT PRIMARY KEY, card TEXT NOT NULL, cents INTEGER NOT NULL, day TEXT NOT NULL, state TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS lapses_of_a_card ON lapses (card);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def next_id(conn):
    return "LP-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM lapses").fetchone()[0]
