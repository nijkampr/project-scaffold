"""What the shop and the handhelds tell us about orders."""
import logging

log = logging.getLogger("feed")


def placed(conn, message):
    """message: {"order", "account", "depot", "cents", "at"}."""
    with conn:
        conn.execute("INSERT OR IGNORE INTO orders (order_no, account, depot, cents, placed_at, state) VALUES "
                     "(?, ?, ?, ?, ?, 'placed')",
                     (message["order"], message["account"], message["depot"], message["cents"], message["at"]))
    log.info("order taken order=%s account=%s depot=%s cents=%d", message["order"], message["account"], message["depot"],
             message["cents"])


def cancelled(conn, message):
    """message: {"order"}."""
    with conn:
        conn.execute("UPDATE orders SET state = 'cancelled' WHERE order_no = ? AND state = 'placed'", (message["order"],))
    log.info("order cancelled order=%s", message["order"])


def delivered(conn, message):
    """message: {"order", "at"}, at: when the driver handed it over. The messages are numbered as they come in (seq)."""
    with conn:
        row = conn.execute("SELECT * FROM orders WHERE order_no = ? AND state = 'placed'", (message["order"],)).fetchone()
        if row is None:
            return
        seq = conn.execute("SELECT COALESCE(MAX(seq), 0) + 1 FROM orders").fetchone()[0]
        conn.execute("UPDATE orders SET state = 'delivered', delivered_at = ?, seq = ? WHERE order_no = ?",
                     (message["at"], seq, message["order"]))
    log.info("delivery taken order=%s depot=%s at=%s", message["order"], row["depot"], message["at"])


def used(conn, message):
    """message: {"grant", "order"}: the checkout took the grant off an order."""
    with conn:
        conn.execute("UPDATE grants SET state = 'used' WHERE id = ? AND state = 'active'", (message["grant"],))
    log.info("credit used grant=%s order=%s", message["grant"], message["order"])
