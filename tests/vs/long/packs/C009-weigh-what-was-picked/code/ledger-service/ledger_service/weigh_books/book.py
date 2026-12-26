"""The nightly run: an entry for every settlement the settlement worker made."""
import logging

from ledger_service.weigh_books import store

log = logging.getLogger("book")


def run(conn, day):
    """Books what came in and has no entry yet. Returns the ids of the entries."""
    made = []
    with conn:
        for row in conn.execute("SELECT * FROM incoming WHERE ref NOT IN (SELECT ref FROM entries) ORDER BY ref").fetchall():
            ident = store.add(conn, row["shop"], "difference", row["ref"], row["order_no"], row["cents"], day)
            log.info("entry booked entry=%s ref=%s shop=%s cents=%d", ident, row["ref"], row["shop"], row["cents"])
            made.append(ident)
    return made
