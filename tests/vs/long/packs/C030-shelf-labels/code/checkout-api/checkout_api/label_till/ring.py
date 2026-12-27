"""A sale at a checkout lane, one line for each kind of goods."""
import logging

from checkout_api.label_till import price, store

log = logging.getLogger("ring")


def sale(conn, message):
    """message: {"sale", "shop", "at", "payer", "items": [{"sku", "qty"}]}. Returns the ids of the lines. A sale that
    comes again is not rung up twice."""
    if conn.execute("SELECT 1 FROM lines WHERE sale = ?", (message["sale"],)).fetchone():
        return []
    made = []
    with conn:
        for item in message["items"]:
            change = price.holding(conn, item["sku"], message["at"])
            if change is None:
                log.warning("no price sale=%s sku=%s", message["sale"], item["sku"])
                continue
            ident, cents = store.next_id(conn), price.amount(change, item["qty"])
            conn.execute("INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)",
                         (ident, message["sale"], message["shop"], item["sku"], item["qty"], cents, message["payer"],
                          message["at"]))
            log.info("rung up line=%s sale=%s shop=%s sku=%s qty=%d cents=%d", ident, message["sale"], message["shop"],
                     item["sku"], item["qty"], cents)
            made.append(ident)
    return made
