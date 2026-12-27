"""Somebody puts money on a card: on the web, or at the counter of a shop."""
import logging

from . import code, store

log = logging.getLogger("loads")


def take(conn, message):
    """message: {"msg", "code", "cents", "at"}. Returns the id of the load, or None for a message seen before."""
    card = code.card_of(message["code"])
    if card is None or conn.execute("SELECT 1 FROM loads WHERE msg = ?", (message["msg"],)).fetchone():
        return None
    with conn:
        ident = store.next_id(conn)
        conn.execute("INSERT INTO loads VALUES (?, ?, ?, ?, ?)",
                     (ident, message["msg"], card, message["cents"], message["at"][:10]))
    log.info('money put on load=%s typed="%s" card=%s cents=%d', ident, message["code"], card, message["cents"])
    return ident
