"""The nightly booking of what came in."""
import logging

from ledger_service.quota_books import store

log = logging.getLogger("book")


def run(conn, day):
    """Books what came in and has no entry yet. Returns the ids of the entries."""
    made = []
    rows = conn.execute("SELECT * FROM incoming WHERE ref NOT IN (SELECT ref FROM entries) ORDER BY ref").fetchall()
    with conn:
        for row in rows:
            cents = -row["cents"]
            ident = store.add(conn, row["shop"], "refund", row["ref"], row["order_no"], cents, day)
            made.append(ident)
            log.info("entry booked entry=%s ref=%s shop=%s cents=%d source=%s", ident, row["ref"], row["shop"], cents,
                     row["source"])
    log.info("booked entries=%d", len(made))
    return made
