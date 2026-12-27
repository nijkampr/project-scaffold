"""The nightly run: a share for each storage fee the settlement worker sent."""
import logging

from ledger_service.locker_shares import store

log = logging.getLogger("share")


def share_of(cents):
    """The half of a fee that goes to the shop, the odd cent with it."""
    return (cents + 1) // 2


def run(conn, day):
    """Gives each new fee its share. Returns the ids."""
    made = []
    with conn:
        for row in conn.execute("SELECT * FROM incoming WHERE fee NOT IN (SELECT fee FROM shares) ORDER BY fee").fetchall():
            cents = share_of(row["cents"])
            ident = store.add(conn, row["shop"], row["fee"], cents, day)
            log.info("share booked share=%s fee=%s shop=%s cents=%d", ident, row["fee"], row["shop"], cents)
            made.append(ident)
    return made
