"""A line of goods sold by weight, as the checkout takes it and charges it."""
import logging

from checkout_api.weigh_estimates import store

log = logging.getLogger("order")


def cents_for(price, grams):
    """price: cents a kilo. Half a cent goes up."""
    return (price * grams + 500) // 1000


def place(conn, order_no, shop, product, price, grams, at):
    """Charges the estimate of a new line. Returns the id of the line."""
    if price <= 0 or grams <= 0:
        raise ValueError("a line has a price and a weight")
    with conn:
        line = store.next_line(conn)
        cents = cents_for(price, grams)
        conn.execute("INSERT INTO lines VALUES (?, ?, ?, ?, ?)", (line, order_no, shop, product, price))
        conn.execute("INSERT INTO estimates VALUES (?, ?, ?, ?)", (line, grams, cents, at))
    log.info("line placed line=%s order=%s shop=%s product=%s grams=%d price=%d cents=%d", line, order_no, shop, product,
             grams, price, cents)
    return line
