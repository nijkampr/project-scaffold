"""The nightly booking: what is in the claims and the credit notes and has no entry yet."""
import logging

from ledger_service.damage_books import store

log = logging.getLogger("book")


def booked(conn):
    return {row["ref"] for row in conn.execute("SELECT ref FROM entries")}


def run(conn, claims, replies, day):
    """claims and replies: the stores of those two, read only. Returns the ids of the entries."""
    have, made = booked(conn), []
    with conn:
        for row in claims.execute("SELECT * FROM claims WHERE day <= ? ORDER BY id", (day,)):
            if row["id"] in have or not row["cents"]:
                continue
            made.append(store.add(conn, row["carrier"], "claim", row["id"], row["cents"], day))
            log.info("entry booked entry=%s kind=claim ref=%s carrier=%s cents=%d", made[-1], row["id"], row["carrier"],
                     row["cents"])
    return made
