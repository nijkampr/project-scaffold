"""What comes over from the vans and from the checkout."""
import logging

log = logging.getLogger("take")


def take(conn, message):
    """A delivery with cool bags {type: delivered, order, customer, cool, day}, or a hand-in the checkout took down
    {type: handin, msg, order, customer, cool, day}."""
    with conn:
        if message["type"] == "delivered":
            log.info("delivery taken order=%s cool=%d", message["order"], message["cool"])
            conn.execute("INSERT OR IGNORE INTO had VALUES (?, ?, ?, ?)", (
                message["order"], message["customer"], message["cool"], message["day"]))
            return
        log.info("handin taken over msg=%s order=%s cool=%d", message["msg"], message["order"], message["cool"])
        conn.execute("INSERT OR IGNORE INTO handins (msg, order_no, customer, cool, day) VALUES (?, ?, ?, ?, ?)", (
            message["msg"], message["order"], message["customer"], message["cool"], message["day"]))
