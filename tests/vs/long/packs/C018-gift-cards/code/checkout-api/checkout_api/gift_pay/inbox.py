"""What the web shop and the checkout send: a card that was sold, a payment, an order that was called off, and somebody
who asks what is left."""
import logging

from . import code, store

log = logging.getLogger("inbox")


def read(message):
    card = code.card_of(message["code"])
    log.info('code read msg=%s order=%s typed="%s"', message.get("msg", "-"), message.get("order", "-"), message["code"])
    return card


def sold(conn, message):
    """message: {"card", "seller", "cents", "at"}."""
    if conn.execute("SELECT 1 FROM cards WHERE id = ?", (message["card"],)).fetchone():
        return False
    with conn:
        conn.execute("INSERT INTO cards VALUES (?, ?, ?)", (message["card"], message["seller"], message["at"][:10]))
        store.add(conn, message["card"], "load", message["cents"], message["at"][:10], ref=message["card"])
    return True


def pay(conn, message):
    """message: {"msg", "order", "code", "cents", "at"}. The money leaves the card at once. Returns the card, or None when
    the message was seen before or the card does not have that much."""
    if conn.execute("SELECT 1 FROM pays WHERE msg = ?", (message["msg"],)).fetchone():
        return None
    card = read(message)
    if card is None or store.balance(conn, card) < message["cents"]:
        log.info("refused order=%s cents=%d", message["order"], message["cents"])
        return None
    with conn:
        conn.execute("INSERT INTO pays VALUES (?, ?, ?, ?, ?)",
                     (message["msg"], message["order"], card, message["cents"], message["at"]))
        move = store.add(conn, card, "hold", -message["cents"], message["at"][:10], message["order"], message["msg"])
    log.info("taken move=%s order=%s card=%s cents=%d", move, message["order"], card, message["cents"])
    return card


def asked(conn, message):
    """message: {"code", "at"}. Returns what is left."""
    card = read(message)
    cents = store.balance(conn, card) if card else 0
    log.info("balance told card=%s cents=%d", card, cents)
    return cents


def take(conn, message):
    """message: one of the above with its "kind": "sold", "pay", "cancelled" or "asked"."""
    return {"sold": sold, "pay": pay, "asked": asked}[message["kind"]](conn, message)
