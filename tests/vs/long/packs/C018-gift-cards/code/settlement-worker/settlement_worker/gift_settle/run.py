"""The run of the evening: what did not come of an order goes back to the card."""
import logging

from . import store

log = logging.getLogger("run")


def run(conn, day):
    """Gives back what of an order delivered up to day was reported and is not given back yet. Returns the ids of the
    givebacks."""
    made = []
    with conn:
        rows = conn.execute("SELECT * FROM orders WHERE state != 'cancelled' AND delivered_on <= ? ORDER BY order_no",
                            (day,)).fetchall()
        for row in rows:
            cents = conn.execute("SELECT COALESCE(SUM(cents), 0) FROM shorts WHERE order_no = ?",
                                 (row["order_no"],)).fetchone()[0]
            given = conn.execute("SELECT COALESCE(SUM(cents), 0) FROM givebacks WHERE order_no = ?",
                                 (row["order_no"],)).fetchone()[0]
            back = min(cents, row["card_cents"]) - given
            if back > 0:
                ident = store.next_id(conn)
                conn.execute("INSERT INTO givebacks VALUES (?, ?, ?, ?)", (ident, row["order_no"], back, day))
                log.info("settled order=%s back=%d giveback=%s", row["order_no"], back, ident)
                made.append(ident)
            conn.execute("UPDATE orders SET state = 'settled' WHERE order_no = ?", (row["order_no"],))
    log.info("run finished day=%s settled=%d givebacks=%d", day, len(rows), len(made))
    return made
