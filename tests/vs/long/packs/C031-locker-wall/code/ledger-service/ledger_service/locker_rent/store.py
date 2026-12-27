"""The store of the rent of the walls."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS movements (
    msg TEXT PRIMARY KEY, wall TEXT NOT NULL, supplier TEXT NOT NULL, box INTEGER NOT NULL, seq INTEGER NOT NULL, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS costs (supplier TEXT NOT NULL, day TEXT NOT NULL, movements INTEGER NOT NULL, cents INTEGER NOT NULL,
    PRIMARY KEY (supplier, day));
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
