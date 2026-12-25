"""The messages of the tills and the web shop."""
import logging

from checkout_api.gift_cards import cards

log = logging.getLogger("inbox")


def known(conn, message):
    """Whether this one was taken before."""
    if message["kind"] != "spend":
        return False
    return conn.execute("SELECT 1 FROM moves WHERE spend = ?", (message["spend"],)).fetchone() is not None


def take(conn, message):
    """message: event, kind (load or spend), card, cents, at and, for a spend, spend, order and till. Returns "taken",
    "known" or "refused"."""
    if known(conn, message):
        log.info("known event=%s", message["event"])
        return "known"
    cents = message["cents"] if message["kind"] == "load" else -message["cents"]
    if cards.balance(conn, message["card"]) + cents < 0:
        log.warning("refused, not enough on the card event=%s card=%s", message["event"], message["card"])
        return "refused"
    move = cards.add_move(conn, message["card"], message["kind"], cents, message["at"], message["event"],
                          message.get("spend"), message.get("order"), message.get("till"))
    log.info("%s taken move=%s event=%s", message["kind"], move, message["event"])
    return "taken"
