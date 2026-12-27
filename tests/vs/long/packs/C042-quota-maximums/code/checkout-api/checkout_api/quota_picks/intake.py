"""An order comes in from the checkout."""
import logging

log = logging.getLogger("intake")


def take(conn, message):
    """Keeps an order and its lines. A message that comes again changes nothing."""
    if conn.execute("SELECT 1 FROM orders WHERE order_no = ?", (message["order_no"],)).fetchone():
        return False
    with conn:
        conn.execute("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, 'open')", (
            message["order_no"], message["hall"], message["postcode"], message["house"], message.get("addition", ""),
            message["day"], message["placed_at"]))
        for line in message["lines"]:
            conn.execute("INSERT INTO lines VALUES (?, ?, ?, ?)",
                         (message["order_no"], line["product"], line["name"], line["units"]))
    log.info("order taken order=%s hall=%s day=%s lines=%d", message["order_no"], message["hall"], message["day"],
             len(message["lines"]))
    return True


def cancel(conn, order_no):
    """A customer calls an order off before it is picked."""
    with conn:
        done = conn.execute("UPDATE orders SET state = 'cancelled' WHERE order_no = ? AND state = 'open'", (order_no,))
    if done.rowcount:
        log.info("order cancelled order=%s", order_no)
    return bool(done.rowcount)
