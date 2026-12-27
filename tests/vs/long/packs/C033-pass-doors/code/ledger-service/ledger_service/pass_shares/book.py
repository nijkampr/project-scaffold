"""The nightly run: the share of a shop for each order that was delivered free on a pass."""
import logging

from ledger_service.pass_shares import store

log = logging.getLogger("book")


def run(conn, day, share_cents):
    """Books each order delivered before day that has none. Returns the ids of the entries."""
    made = []
    rows = conn.execute(
        "SELECT i.* FROM incoming i WHERE i.kind = 'delivered' AND i.fee_cents = 0 AND i.pass_id IS NOT NULL AND i.at < ? "
        "AND i.order_no NOT IN (SELECT order_no FROM entries WHERE kind = 'share') ORDER BY i.seq", (day,)).fetchall()
    for row in rows:
        made.append(store.add(conn, row["shop"], "share", row["order_no"], row["pass_id"], share_cents, day))
        log.info("entry booked entry=%s order=%s shop=%s pass=%s cents=%d", made[-1], row["order_no"], row["shop"],
                 row["pass_id"], share_cents)
    log.info("book finished made=%d", len(made))
    return made
