"""The database file and its schema. See docs/database.md."""
import os
import re
import sqlite3

from toolhire.errors import HireError

SCHEMA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "schema")

# Columns added after a table first existed: (table, column, declaration). Older databases get them on start.
LATER_COLUMNS = (
    ("customers", "blocked", "INTEGER NOT NULL DEFAULT 0"),
    ("tools", "retired", "INTEGER NOT NULL DEFAULT 0"),
    ("rentals", "late_cents", "INTEGER NOT NULL DEFAULT 0"),
)


def schema_files():
    """(name, text) of the schema files, in number order."""
    found = []
    for name in sorted(os.listdir(SCHEMA_DIR)):
        if re.match(r"\d{3}_\w+\.sql$", name):
            with open(os.path.join(SCHEMA_DIR, name), encoding="utf-8") as handle:
                found.append((name, handle.read()))
    return found


def columns(conn, table):
    return [row[1] for row in conn.execute("PRAGMA table_info(%s)" % table)]


def prepare(conn):
    """Bring a database up to date. 001 only makes what is missing, the other files run once each."""
    conn.execute("CREATE TABLE IF NOT EXISTS schema_files (name TEXT PRIMARY KEY)")
    done = {row[0] for row in conn.execute("SELECT name FROM schema_files")}
    for name, script in schema_files():
        if name.startswith("001_"):
            conn.executescript(script)
        elif name not in done:
            conn.executescript(script)
        conn.execute("INSERT OR IGNORE INTO schema_files (name) VALUES (?)", (name,))
    for table, column, declaration in LATER_COLUMNS:
        if column not in columns(conn, table):
            conn.execute("ALTER TABLE %s ADD COLUMN %s %s" % (table, column, declaration))
    conn.commit()


def connect(path, create=False):
    """A connection with the schema up to date. Only init makes a new file."""
    if not create and not os.path.isfile(path):
        raise HireError("no database at %s: run init first" % path)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    prepare(conn)
    return conn
