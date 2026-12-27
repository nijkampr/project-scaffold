"""The nightly run: a charge for every order of before today that has a price."""
import logging

from settlement_worker.fee_debits import store

log = logging.getLogger("charge")


def due(conn, day):
    """The orders of before day that have no charge yet."""
    return conn.execute(
        "SELECT '' AS id, c.order_no, c.cents FROM closed c WHERE c.day < ? AND c.cents > 0 "
        "AND c.order_no NOT IN (SELECT order_no FROM charges) ORDER BY c.order_no", (day,)).fetchall()


def run(conn, day):
    """Returns the ids of the charges it made."""
    made = []
    with conn:
        for row in due(conn, day):
            ident = store.next_charge(conn)
            conn.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, 'open', NULL)",
                         (ident, row["order_no"], row["id"], row["cents"], day))
            log.info("charged charge=%s order=%s delivery=%s cents=%d", ident, row["order_no"], row["id"], row["cents"])
            made.append(ident)
    return made
