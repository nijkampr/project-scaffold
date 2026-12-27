"""The nightly run: an order that ran out of time goes back."""
import logging

from settlement_worker.locker_returns import store

log = logging.getLogger("run")
FEE = 350


def run(conn, day):
    """Makes the returns of the orders that ran out of time before day. Returns their ids."""
    rows = conn.execute(
        "SELECT order_no, MIN(id) AS parcel, SUM(cents) AS cents, "
        "MAX(refused_at IS NOT NULL AND refused_at < until) AS early FROM parcels WHERE state = 'expired' AND done_at < ? AND "
        "order_no NOT IN (SELECT order_no FROM returns) GROUP BY order_no ORDER BY parcel", (day,)).fetchall()
    made = []
    with conn:
        for row in rows:
            ident = store.next_id(conn)
            fee = 0 if row["early"] else FEE  # turned away before his time: he did not fail to come
            conn.execute("INSERT INTO returns VALUES (?, ?, ?, ?, ?, ?, 'open', NULL)",
                         (ident, row["parcel"], row["order_no"], row["cents"], fee, day))
            log.info("return made return=%s parcel=%s order=%s cents=%d fee=%d", ident, row["parcel"], row["order_no"],
                     row["cents"], fee)
            made.append(ident)
    return made
