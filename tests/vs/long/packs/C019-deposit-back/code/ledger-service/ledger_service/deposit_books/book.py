"""The nightly run: an entry for each payout the books do not have."""
import logging

from ledger_service.deposit_books import store

log = logging.getLogger("book")


def run(conn, day):
    """Books the payouts that came in and have no entry. Returns the ids of the entries."""
    rows = conn.execute("SELECT * FROM incoming WHERE payout NOT IN (SELECT payout FROM entries) ORDER BY payout").fetchall()
    made = []
    with conn:
        for row in rows:
            ident = store.next_id(conn)
            conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?)", (ident, row["payout"], row["customer"], row["cents"], day))
            log.info("entry booked entry=%s payout=%s customer=%s cents=%d", ident, row["payout"], row["customer"], row["cents"])
            made.append(ident)
    return made
