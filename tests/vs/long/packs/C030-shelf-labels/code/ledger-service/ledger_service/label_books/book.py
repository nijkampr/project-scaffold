"""The night booking: what each shop pays for the prices that went to its shelves."""
import logging

from ledger_service.label_books import store

log = logging.getLogger("book")


def run(conn, day, cents):
    """Books every message of before day that has no entry yet, cents each. Returns the ids of the entries."""
    made = []
    rows = conn.execute("SELECT * FROM feed WHERE day < ? AND msg NOT IN (SELECT ref FROM entries WHERE kind = 'price') "
                        "ORDER BY day, msg", (day,)).fetchall()
    with conn:
        for row in rows:
            ident = store.add(conn, row["shop"], "price", row["msg"], cents, day)
            log.info("entry booked entry=%s shop=%s ref=%s cents=%d", ident, row["shop"], row["msg"], cents)
            made.append(ident)
    log.info("booking finished day=%s entries=%d", day, len(made))
    return made
