"""A reminder with a late fee for an invoice that is not paid in time."""
import datetime as dt
import logging

from settlement_worker.bill_payments import store

log = logging.getLogger("remind")


def run(conn, day, fee_cents, after_days):
    """The invoices sent after_days before day, or longer ago, that are not paid. Returns the ids of the fees."""
    limit = (dt.date.fromisoformat(day) - dt.timedelta(days=after_days)).isoformat()
    made = []
    with conn:
        rows = conn.execute("SELECT o.*, (SELECT COALESCE(SUM(cents), 0) FROM allocations a WHERE a.invoice = o.invoice) AS paid "
                            "FROM open_items o WHERE o.sent_on <= ? AND o.invoice NOT IN (SELECT invoice FROM fees) "
                            "ORDER BY o.invoice", (limit,)).fetchall()
        for row in rows:
            if row["paid"] >= row["cents"]:
                continue
            ident = store.next_id(conn, "fees", "LF")
            conn.execute("INSERT INTO fees VALUES (?, ?, ?, ?, ?, 'open')", (ident, row["invoice"], row["account"], fee_cents, day))
            log.info("reminder sent fee=%s invoice=%s account=%s cents=%d", ident, row["invoice"], row["account"], fee_cents)
            made.append(ident)
    return made
