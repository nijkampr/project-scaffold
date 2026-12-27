"""The nightly booking: an entry for each message that has none."""
import logging

from ledger_service.match_books import store

log = logging.getLogger("book")


def run(conn, day):
    """Books what came in and is not booked. Returns the ids of the entries."""
    rows = conn.execute("SELECT i.* FROM incoming i WHERE i.msg NOT IN (SELECT msg FROM entries WHERE msg IS NOT NULL) "
                        "ORDER BY i.msg").fetchall()
    made = []
    with conn:
        for row in rows:
            cents = row["cents"] if row["kind"] == "write-off" else -row["cents"]
            ident = store.add(conn, row["shop"], row["kind"], row["ref"], row["order_no"], cents, day, msg=row["msg"])
            log.info("entry booked entry=%s kind=%s ref=%s shop=%s cents=%d", ident, row["kind"], row["ref"], row["shop"], cents)
            made.append(ident)
    log.info("run finished booked=%d", len(made))
    return made
