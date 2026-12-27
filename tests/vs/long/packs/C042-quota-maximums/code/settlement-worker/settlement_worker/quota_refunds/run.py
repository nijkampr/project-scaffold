"""The nightly run: a refund for each thing that was taken off and has none."""
import logging

from settlement_worker.quota_refunds import price, store

log = logging.getLogger("run")


def run(conn, day):
    """Makes the refunds of what came off before a day. A unit given back to the order is a refund below zero, which
    is taken from the next transfer. Returns the ids."""
    made = []
    rows = conn.execute("SELECT * FROM facts WHERE day < ? AND removal NOT IN (SELECT removal FROM refunds) "
                        "ORDER BY removal", (day,)).fetchall()
    with conn:
        for row in rows:
            cents = row["units"] * price.of(conn, row["product"], row["name"])
            ident = store.next_id(conn)
            conn.execute("INSERT INTO refunds VALUES (?, ?, ?, ?, 'open', ?, NULL, NULL)",
                         (ident, row["removal"], row["order_no"], cents, day))
            made.append(ident)
            log.info("refund made refund=%s removal=%s order=%s cents=%d", ident, row["removal"], row["order_no"], cents)
    log.info("run finished made=%d", len(made))
    return made
