"""Orders as they are placed and called off: what the close needs to know of them."""
import logging

log = logging.getLogger("order")

KINDS = ("day", "evening", "hour")


class Refused(Exception):
    """An order that cannot be taken or called off."""


def place(conn, order_no, customer, kind, day, goods, off, quoted, free_from, at):
    """Keeps an order, and beside it what the checkout showed for delivery. The quote never changes afterwards."""
    if kind not in KINDS:
        raise Refused("no window of the kind %s" % kind)
    if off > goods:
        raise Refused("more off than the basket holds: %s" % order_no)
    with conn:
        conn.execute("INSERT INTO orders (order_no, customer, kind, day, goods, off, state, placed_at) "
                     "VALUES (?, ?, ?, ?, ?, ?, 'open', ?)", (order_no, customer, kind, day, goods, off, at))
        conn.execute("INSERT INTO quotes (order_no, goods, off, cents, free_from) VALUES (?, ?, ?, ?, ?)",
                     (order_no, goods, off, quoted, free_from))
    log.info("order placed order=%s customer=%s kind=%s day=%s goods=%d off=%d quoted=%d", order_no, customer, kind, day,
             goods, off, quoted)


def cancel(conn, order_no):
    """Calls an order off. One that has a price already is on a van's list and stays."""
    with conn:
        if conn.execute("SELECT 1 FROM fees WHERE order_no = ?", (order_no,)).fetchone():
            raise Refused("closed already: %s" % order_no)
        if not conn.execute("UPDATE orders SET state = 'cancelled' WHERE order_no = ? AND state = 'open'",
                            (order_no,)).rowcount:
            raise Refused("no open order %s" % order_no)
    log.info("order cancelled order=%s", order_no)
