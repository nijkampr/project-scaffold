"""The run of the night: an entry on the account of a supplier for every shortage that has none."""
import logging

from ledger_service.subst_books import store

log = logging.getLogger("book")


def run(conn, day, fee_cents):
    """Books what was short, with the fee for each pack. Returns the ids of the entries."""
    made = []
    rows = conn.execute("SELECT * FROM shortages WHERE pick NOT IN (SELECT pick FROM entries) "
                        "AND pick NOT IN (SELECT pick FROM waived) ORDER BY picked_at, pick").fetchall()
    with conn:
        for row in rows:
            ident, cents = store.next_id(conn), row["packs"] * fee_cents
            conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?)", (ident, row["supplier"], row["pick"], cents, day))
            log.info("entry booked entry=%s supplier=%s pick=%s packs=%d cents=%d", ident, row["supplier"], row["pick"],
                     row["packs"], cents)
            made.append(ident)
    return made
