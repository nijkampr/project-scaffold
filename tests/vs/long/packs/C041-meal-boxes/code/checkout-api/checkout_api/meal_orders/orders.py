"""What a box costs when it is ordered."""
import logging

log = logging.getLogger("orders")


def price_of(conn, box, portions, day, prices):
    """The price of a box for so many portions. prices: {box: {portions: cents}}, from the settings."""
    return prices[box][str(portions)]


def place(conn, order, box, portions, day, at, prices):
    """Takes an order once. Returns what it costs, or None when the order is here already."""
    if conn.execute("SELECT 1 FROM orders WHERE id = ?", (order,)).fetchone():
        return None
    cents = price_of(conn, box, portions, at[:10], prices)
    with conn:
        conn.execute("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, 'ok')", (order, box, portions, day, cents, at))
    log.info("order placed order=%s box=%s portions=%d day=%s cents=%d", order, box, portions, day, cents)
    return cents


def cancel(conn, order):
    with conn:
        conn.execute("UPDATE orders SET state = 'cancelled' WHERE id = ?", (order,))
    log.info("order cancelled order=%s", order)
