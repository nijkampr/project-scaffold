"""Takes the messages of the handhelds, as the gateway brings them."""
import logging

from checkout_api.takeback_door import store

log = logging.getLogger("intake")


def take(conn, message):
    """message: {msg, handheld, press, order, visit, sku, qty, reason, carrier, day, at}. Returns the id of the
    hand-back, or None for one that is there already."""
    if conn.execute("SELECT 1 FROM handbacks WHERE visit_no = ? AND sku = ? AND reason = ? AND day = ?",
                    (message["visit"], message["sku"], message["reason"], message["day"])).fetchone():
        log.info("message seen before msg=%s", message["msg"])
        return None
    ident = store.next_id(conn, "handbacks", "GB")
    conn.execute("INSERT INTO handbacks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'taken')", (
        ident, message["msg"], message["order"], message["visit"], message["sku"], message["qty"], message["reason"],
        message["carrier"], message["day"], message["at"]))
    log.info("hand-back taken id=%s msg=%s press=%s handheld=%s order=%s sku=%s qty=%d reason=%s", ident, message["msg"],
             message["press"], message["handheld"], message["order"], message["sku"], message["qty"], message["reason"])
    return ident
