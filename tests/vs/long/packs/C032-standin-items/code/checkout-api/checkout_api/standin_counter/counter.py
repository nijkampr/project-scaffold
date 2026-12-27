"""What a customer pays at the counter for the stand-ins of his pickup order."""
import logging

from checkout_api.standin_counter import store

log = logging.getLogger("counter")


def due(row):
    """For one stand-in: what it is worth, and never more than the packs it stands in for cost."""
    return min(row["sub_qty"] * row["sub_cents"], row["cents_each"] * row["short"])


def settle(conn, order_no, day):
    """Books what the stand-ins of an order cost, once. Returns the cents."""
    paid = conn.execute("SELECT cents FROM payments WHERE order_no = ?", (order_no,)).fetchone()
    if paid:
        return paid["cents"]
    cents = sum(due(row) for row in conn.execute("SELECT * FROM lines WHERE order_no = ?", (order_no,)))
    with conn:
        conn.execute("INSERT INTO payments VALUES (?, ?, ?)", (order_no, cents, day))
    log.info("collected order=%s cents=%d", order_no, cents)
    return cents
