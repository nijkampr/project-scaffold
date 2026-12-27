"""A claim on the supplier for every line that came short from him."""
import logging

from ledger_service.standin_claims import store

log = logging.getLogger("claim")


def run(conn, day):
    """Claims what was short up to day and has no claim yet. Returns the ids."""
    rows = conn.execute("SELECT * FROM shortages WHERE day <= ? AND id NOT IN (SELECT shortage FROM claims) ORDER BY id",
                        (day,)).fetchall()
    made = []
    with conn:
        for row in rows:
            ident, cents = store.next_id(conn), row["short"] * row["cents_each"]
            conn.execute("INSERT INTO claims VALUES (?, ?, ?, ?, ?)", (ident, row["id"], row["supplier"], cents, day))
            log.info("claim made claim=%s shortage=%s supplier=%s cents=%d", ident, row["id"], row["supplier"], cents)
            made.append(ident)
    log.info("run finished made=%d", len(made))
    return made
