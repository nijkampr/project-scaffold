"""Opening a database and writing to it.

Connections are in autocommit mode. A function that writes more than one row
does so inside `transaction`, which may be nested.
"""
import contextlib
import os
import sqlite3

from ..errors import ShopError
from . import migrations


def _open(path):
    conn = sqlite3.connect(path, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init(path):
    """Create the database file, or upgrade the one that is there."""
    conn = _open(path)
    try:
        migrations.migrate(conn)
    except sqlite3.DatabaseError as error:
        conn.close()
        raise ShopError("cannot use %s as a database: %s" % (path, error))
    return conn


def connect(path):
    """Open an existing shop database, upgrading it when it is older."""
    if not os.path.isfile(path):
        raise ShopError("no database at %s, run init first" % path)
    conn = _open(path)
    try:
        current = migrations.version(conn)
        if current == 0:
            raise ShopError("%s is not a shop database, run init first" % path)
        migrations.migrate(conn)
    except sqlite3.DatabaseError as error:
        conn.close()
        raise ShopError("cannot use %s as a database: %s" % (path, error))
    except ShopError:
        conn.close()
        raise
    return conn


@contextlib.contextmanager
def transaction(conn):
    """Keep all writes of the block, or none of them."""
    conn.execute("SAVEPOINT shop")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK TO shop")
        conn.execute("RELEASE shop")
        raise
    conn.execute("RELEASE shop")


def insert(conn, table, values):
    """Insert one row from a column -> value mapping and return its id."""
    columns = list(values)
    sql = "INSERT INTO %s (%s) VALUES (%s)" % (
        table, ", ".join(columns), ", ".join("?" for _ in columns))
    return conn.execute(sql, [values[column] for column in columns]).lastrowid
