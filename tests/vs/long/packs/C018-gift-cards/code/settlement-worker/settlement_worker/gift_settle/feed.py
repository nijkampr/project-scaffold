"""What comes in about an order that was paid with a card."""
import logging

from . import store

log = logging.getLogger("feed")


def paid(conn, message):
    """message: {"msg", "order", "cents"}: a card paid this much of an order."""
    if conn.execute("SELECT 1 FROM seen WHERE msg = ?", (message["msg"],)).fetchone():
        return
    conn.execute("INSERT INTO seen VALUES (?)", (message["msg"],))
    conn.execute("INSERT INTO orders VALUES (?, ?, NULL, 'open') ON CONFLICT (order_no) "
                 "DO UPDATE SET card_cents = card_cents + excluded.card_cents", (message["order"], message["cents"]))
    log.info("paid by card order=%s cents=%d", message["order"], message["cents"])


def delivered(conn, message):
    """message: {"order", "at"}."""
    conn.execute("UPDATE orders SET delivered_on = ? WHERE order_no = ? AND state = 'open'",
                 (message["at"][:10], message["order"]))
    log.info("delivered order=%s", message["order"])


def cancelled(conn, message):
    """message: {"order"}."""
    conn.execute("UPDATE orders SET state = 'cancelled' WHERE order_no = ?", (message["order"],))


def short(conn, message):
    """message: {"order", "line", "cents"}: a line of an order that did not come. The app of a driver sends it, and sends
    it again when it is not sure."""
    log.info("short reported order=%s line=%d cents=%d", message["order"], message["line"], message["cents"])
    conn.execute("INSERT OR IGNORE INTO shorts SELECT ?, ?, ? FROM orders WHERE order_no = ?",
                 (message["order"], message["line"], message["cents"], message["order"]))


def take(conn, message):
    """message: one of the above with its "kind": "paid", "delivered", "cancelled" or "short"."""
    with conn:
        {"paid": paid, "delivered": delivered, "cancelled": cancelled, "short": short}[message["kind"]](conn, message)
