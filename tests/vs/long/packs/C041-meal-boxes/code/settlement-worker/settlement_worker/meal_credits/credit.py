"""The credits of what was not in a box, and the transfer that pays them out."""
import logging

from settlement_worker.meal_credits import store

log = logging.getLogger("credit")


def cents_of(conn, miss):
    """What the shelf asks for what was not there."""
    row = conn.execute("SELECT shelf_cents FROM products WHERE sku = ?", (miss["sku"],)).fetchone()
    return row["shelf_cents"] * miss["packs"]


def run(conn, day):
    """A credit for each miss up to a day that has none yet. Returns the ids."""
    misses = conn.execute("SELECT * FROM misses m WHERE day <= ? AND NOT EXISTS (SELECT 1 FROM credits c WHERE c.order_id = "
                          "m.order_id AND c.name = m.name) ORDER BY day, order_id, name", (day,)).fetchall()
    made = []
    with conn:
        for miss in misses:
            cents = cents_of(conn, miss)
            ident = store.add(conn, miss["order_id"], miss["name"], cents, day)
            log.info("credit made credit=%s order=%s name=%s cents=%d", ident, miss["order_id"],
                     miss["name"].replace(" ", "_"), cents)
            made.append(ident)
    return made


def pay(conn, day):
    """The open credits go back to the card of the customer."""
    with conn:
        paid = conn.execute("UPDATE credits SET state = 'paid' WHERE state = 'open' AND made_on < ?", (day,)).rowcount
    log.info("credits paid day=%s rows=%d", day, paid)
    return paid
