"""The nightly run: a receipt for every delivered order, and the sending of them."""
import logging
import sqlite3

from ledger_service.swap_receipts import store

log = logging.getLogger("swap_receipts")


def make(conn, orders_path, day):
    """A receipt for each order delivered before day that has none. Returns the ids."""
    orders = sqlite3.connect(orders_path)
    orders.row_factory = sqlite3.Row
    rows = orders.execute("SELECT order_no, door, ordered_door, bill_door, EXISTS (SELECT 1 FROM moves m WHERE "
                          "m.order_no = o.order_no AND m.state = 'done') AS changed FROM orders o WHERE day < ? ORDER BY order_no",
                          (day,)).fetchall()
    orders.close()
    had = {row[0] for row in conn.execute("SELECT order_no FROM receipts")}
    made = []
    with conn:
        for order in rows:
            if order["order_no"] in had:
                continue
            door = order["bill_door"] or order["ordered_door"]
            ident = store.add(conn, order["order_no"], door, day)
            log.info("receipt made receipt=%s order=%s door=%s", ident, order["order_no"], door)
            made.append(ident)
    return made


def send(conn, day):
    """Sends the open receipts. Returns how many."""
    with conn:
        count = conn.execute("UPDATE receipts SET state = 'sent', sent_on = ? WHERE state = 'open' AND made_on <= ?",
                             (day, day)).rowcount
    log.info("receipts sent count=%d", count)
    return count
