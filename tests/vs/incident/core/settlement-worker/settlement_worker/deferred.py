"""Settlements that are not completed when the booking arrives, but by a scheduled run."""
import logging

from settlement_worker import db

log = logging.getLogger("deferred")

SCHEMA = """
CREATE TABLE IF NOT EXISTS deferred (job TEXT PRIMARY KEY, entry_id TEXT NOT NULL, booked_at TEXT NOT NULL);
"""


#+ 2026-01-29 deferred: settle some methods in a morning run instead of at once
def is_deferred(method, settings):
    return method in settings.get("settle.deferred_methods", ())


def add(conn, job, entry_id, booked_at):
    conn.execute("INSERT OR IGNORE INTO deferred VALUES (?, ?, ?)", (job, entry_id, booked_at))
    log.debug("settlement deferred job=%s", job)
#-

#+ 2026-01-30 deferred: the run takes the bookings inside its window
def due(conn, since):
    """Bookings the run is responsible for: those made since the start of its window."""
    return conn.execute("SELECT job, entry_id FROM deferred WHERE booked_at >= ? ORDER BY booked_at",
                        (since,)).fetchall()


def run(conn, since):
    done = 0
    for row in due(conn, since):
        db.set_status(conn, row["job"], "settled", row["entry_id"])
        log.info("settlement complete job=%s entry=%s", row["job"], row["entry_id"])
        conn.execute("DELETE FROM deferred WHERE job = ?", (row["job"],))
        done += 1
    return done
#-
