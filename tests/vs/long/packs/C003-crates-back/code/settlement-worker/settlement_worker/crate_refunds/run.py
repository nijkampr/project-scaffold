"""The nightly run: a refund for every return that has none yet."""
import logging

from settlement_worker.crate_refunds import store

log = logging.getLogger("run")


def run(conn, day, rates):
    """Makes the refunds of the returns of before day. Returns the rows it made."""
    made = []
    rows = conn.execute("SELECT r.*, d.cents_each FROM returns r JOIN deposits d USING (order_no, size) "
                        "WHERE r.at < ? AND r.id NOT IN (SELECT return_id FROM refunds) ORDER BY r.number",
                        (day,)).fetchall()
    with conn:
        for row in rows:
            if row["state"] == "damaged":
                continue
            ident, cents = store.next_id(conn), row["crates"] * row["cents_each"]
            conn.execute("INSERT INTO refunds VALUES (?, ?, ?, ?, 'open', ?, NULL, NULL)",
                         (ident, row["id"], row["order_no"], cents, day))
            log.info("refund made refund=%s return=%s order=%s cents=%d", ident, row["id"], row["order_no"], cents)
            made.append(ident)
    log.info("run finished made=%d", len(made))
    return [conn.execute("SELECT * FROM refunds WHERE id = ?", (ident,)).fetchone() for ident in made]
