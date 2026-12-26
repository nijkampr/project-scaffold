"""Books each invoice that came in."""
import logging

from ledger_service.bill_books import store

log = logging.getLogger("book")


def run(conn, day):
    """The invoices up to day that are not booked. Returns the ids of the entries written or changed."""
    made = []
    with conn:
        rows = conn.execute("SELECT * FROM incoming WHERE booked = 0 AND issued_on <= ? ORDER BY issued_on, invoice",
                            (day,)).fetchall()
        for row in rows:
            old = conn.execute("SELECT * FROM entries WHERE ref = ?", (row["invoice"],)).fetchone()
            if old is None:
                ident = store.next_id(conn)
                conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, NULL)",
                             (ident, row["account"], row["issued_on"][:7], row["invoice"], row["cents"], day))
                log.info("entry booked entry=%s account=%s ref=%s cents=%d", ident, row["account"], row["invoice"], row["cents"])
                made.append(ident)
            conn.execute("UPDATE incoming SET booked = 1 WHERE invoice = ?", (row["invoice"],))
    return made
