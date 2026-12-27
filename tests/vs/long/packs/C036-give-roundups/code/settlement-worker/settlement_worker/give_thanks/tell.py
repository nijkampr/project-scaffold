"""The messages that go after a payout has been sent."""
import logging

from settlement_worker.give_thanks import store

log = logging.getLogger("tell")


def tell(conn, payouts, day):
    """A message for each line of a sent payout whose order has none. payouts: the store of give_payouts."""
    have = {row["order_no"] for row in conn.execute("SELECT order_no FROM messages")}
    rows = payouts.execute("SELECT l.order_no, l.cents, p.charity FROM lines l JOIN payouts p ON p.id = l.payout "
                           "WHERE p.state = 'sent' AND p.sent_on < ? ORDER BY l.order_no", (day,)).fetchall()
    made = []
    with conn:
        for row in rows:
            if row["order_no"] in have:
                continue
            ident = store.next_id(conn)
            conn.execute("INSERT INTO messages VALUES (?, ?, 'thanks', ?, ?, ?)",
                         (ident, row["order_no"], row["charity"], row["cents"], day))
            log.info("told message=%s order=%s charity=%s cents=%d", ident, row["order_no"], row["charity"], row["cents"])
            made.append(ident)
    return made
