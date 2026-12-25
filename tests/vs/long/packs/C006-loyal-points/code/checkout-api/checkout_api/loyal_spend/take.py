"""The request of the app: take points off an account, as a discount on a basket."""
import logging

from checkout_api.loyal_spend import store

log = logging.getLogger("spend")


def take(conn, message, settings):
    """message: req, account, cart, points, at and, from a newer app, press. Returns the id of the spend, None when nothing
    is taken."""
    log.info("discount asked req=%s press=%s account=%s cart=%s points=%d", message["req"], message.get("press") or "-",
             message["account"], message["cart"], message["points"])
    if message["points"] < settings["min_points"]:
        log.info("too few asked req=%s points=%d least=%d", message["req"], message["points"], settings["min_points"])
        return None
    if conn.execute("SELECT 1 FROM spends WHERE cart = ?", (message["cart"],)).fetchone():
        log.info("basket has its discount cart=%s", message["cart"])
        return None
    with conn:
        ident = store.next_id(conn, "spends", "SP")
        conn.execute("INSERT INTO spends VALUES (?, ?, ?, ?, ?, ?, ?)", (
            ident, message["req"], message["account"], message["cart"], message["points"], message["at"][:10], message["at"]))
    log.info("points spent spend=%s req=%s points=%d", ident, message["req"], message["points"])
    return ident
