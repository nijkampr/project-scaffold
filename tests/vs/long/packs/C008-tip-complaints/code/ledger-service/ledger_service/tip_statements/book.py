"""The nightly booking of what came in."""
import logging

from ledger_service.tip_statements import store

log = logging.getLogger("book")


def run(conn):
    """An entry for each thing that came in and has none. Returns the ids."""
    made = []
    with conn:
        for row in conn.execute("SELECT * FROM incoming WHERE ref NOT IN (SELECT ref FROM entries) ORDER BY ref").fetchall():
            ident = store.next_id(conn)
            conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, NULL)",
                         (ident, row["driver"], row["order_no"], row["ref"], row["cents"], row["day"]))
            log.info("entry booked entry=%s ref=%s driver=%s cents=%d", ident, row["ref"], row["driver"], row["cents"])
            made.append(ident)
    return made
