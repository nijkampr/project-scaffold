"""An event handled twice changes nothing the second time."""
import logging

log = logging.getLogger("idempotency")


#+ 2025-05-27 idempotency: remember the events that were handled
def first_time(conn, event_id):
    cursor = conn.execute("INSERT OR IGNORE INTO seen (event_id) VALUES (?)", (event_id,))
    return cursor.rowcount == 1
#-

#+ 2025-09-10 idempotency: keep the table small
def trim(conn, keep=100000):
    cursor = conn.execute("DELETE FROM seen WHERE rowid <= (SELECT MAX(rowid) FROM seen) - ?", (keep,))
    return cursor.rowcount
#-
