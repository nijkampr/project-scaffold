"""A copy of the database file, checked before it counts."""
import os
import sqlite3

from toolhire.errors import HireError


def copy(conn, path):
    """Into a new file only, so that yesterday's copy is never written over."""
    if os.path.exists(path):
        raise HireError("%s is already there" % path)
    target = sqlite3.connect(path)
    try:
        conn.commit()
        conn.backup(target)
        result = target.execute("PRAGMA integrity_check").fetchone()[0]
    finally:
        target.close()
    if result != "ok":
        os.remove(path)
        raise HireError("the copy is damaged: %s" % result)


def verify(path):
    """The number of rentals in a copy, so that whoever restores it knows what is in there."""
    if not os.path.isfile(path):
        raise HireError("no file %s" % path)
    other = sqlite3.connect("file:%s?mode=ro" % os.path.abspath(path), uri=True)
    try:
        if other.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise HireError("%s is damaged" % path)
        return other.execute("SELECT COUNT(*) FROM rentals").fetchone()[0]
    except sqlite3.DatabaseError as error:
        raise HireError("%s is not a database of this shop: %s" % (path, error))
    finally:
        other.close()
