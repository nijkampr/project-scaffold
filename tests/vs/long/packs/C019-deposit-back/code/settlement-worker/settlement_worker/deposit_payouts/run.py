"""The nightly run: a payout for every hand-in that has none yet."""
import logging

from settlement_worker.deposit_payouts import store

log = logging.getLogger("run")


def run(conn, day, rates):
    """Pays the hand-ins of before day. rates: {kind: cents a bottle or can}. Returns the rows it made."""
    rows = conn.execute("SELECT * FROM handins WHERE state = 'taken' AND at < ? "
                        "AND id NOT IN (SELECT handin_id FROM payouts) AND id NOT IN (SELECT handin_id FROM by_hand) "
                        "ORDER BY id", (day,)).fetchall()
    made = []
    with conn:
        for row in rows:
            cents = row["count"] * rates[row["kind"]]
            if not cents:
                continue
            ident = store.next_id(conn)
            conn.execute("INSERT INTO payouts VALUES (?, ?, ?, ?, 'open', ?, NULL)",
                         (ident, row["id"], row["customer"], cents, day))
            log.info("payout made payout=%s handin=%s customer=%s cents=%d", ident, row["id"], row["customer"], cents)
            made.append(ident)
    log.info("run finished made=%d", len(made))
    return [conn.execute("SELECT * FROM payouts WHERE id = ?", (ident,)).fetchone() for ident in made]
