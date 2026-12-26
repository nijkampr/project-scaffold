"""Takes what the device of a driver sends when he hands an order over."""
import logging

log = logging.getLogger("take")


def take(conn, message):
    """message: {msg, order, driver, carrier, boxes, at}. An order that is there already stays as it is."""
    log.info("handed over msg=%s order=%s driver=%s carrier=%s boxes=%d", message["msg"], message["order"],
             message["driver"], message["carrier"], message["boxes"])
    with conn:
        done = conn.execute("INSERT OR IGNORE INTO orders VALUES (?, ?, ?, ?, ?, ?)",
                            (message["order"], message["driver"], message["carrier"], message["boxes"], message["msg"],
                             message["at"]))
    return done.rowcount == 1
