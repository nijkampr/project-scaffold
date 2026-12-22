"""Notes on an order: what somebody needs to know when handling it.

A note can be added to an order in any status. Notes are never changed.
"""
from .. import audit, dates
from ..db.connect import insert, transaction
from ..errors import require
from . import create

MAX_NOTE = 500


def add(conn, order_id, text, date):
    """Add a note and return its id."""
    create.get(conn, order_id)
    dates.check(date)
    value = (text or "").strip()
    require(value != "", "a note needs a text")
    require(len(value) <= MAX_NOTE, "a note is at most %d characters" % MAX_NOTE)
    with transaction(conn):
        note_id = insert(conn, "order_notes",
                         {"order_id": order_id, "date": date, "text": value})
        audit.write(conn, order_id, "note", note_id=note_id, date=date, text=value)
    return note_id


def for_order(conn, order_id):
    """The notes of an order in the order they were entered."""
    create.get(conn, order_id)
    return conn.execute(
        "SELECT id, order_id, date, text FROM order_notes WHERE order_id = ? ORDER BY id",
        (order_id,)).fetchall()


def render(conn, order_id):
    """The text of `order notes`."""
    rows = for_order(conn, order_id)
    if not rows:
        return "No notes."
    return "\n".join("%s  %s" % (row["date"], row["text"]) for row in rows)
