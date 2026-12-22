"""Clearing out drafts that nobody finished.

Nothing is deleted: an old draft is cancelled, which leaves its audit trail.
"""
from .. import dates
from ..db.connect import transaction
from ..orders import status


def old_drafts(conn, before):
    """The ids of drafts dated before the given day."""
    dates.check(before)
    rows = conn.execute(
        "SELECT id FROM orders WHERE status = 'draft' AND date < ? ORDER BY id",
        (before,)).fetchall()
    return [row["id"] for row in rows]


def purge_drafts(conn, before):
    """Cancel every draft dated before the day and return their ids."""
    ids = old_drafts(conn, before)
    with transaction(conn):
        for order_id in ids:
            status.cancel(conn, order_id)
    return ids
