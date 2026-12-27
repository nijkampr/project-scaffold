"""A sale at the counter."""
import logging

from checkout_api.vat_counter import store

log = logging.getLogger("counter")


def vat_of(cents, percent):
    """The tax inside an amount that has it in: to the cent, half a cent up."""
    return (2 * cents * percent + 100 + percent) // (2 * (100 + percent))


def sell(conn, rates, message):
    """Makes the receipt of a sale. message: {"point", "shop", "day", "lines": [{"sku", "qty", "cents"}]}.
    Returns the id of the receipt."""
    with conn:
        ident = store.next_id(conn, "receipts", "VK")
        parts = {}
        for item in message["lines"]:
            product = rates.execute("SELECT percent FROM products WHERE sku = ?", (item["sku"],)).fetchone()
            vat = vat_of(item["cents"], product["percent"])
            cents, tax = parts.get(product["percent"], (0, 0))
            parts[product["percent"]] = (cents + item["cents"], tax + vat)
        total, tax = sum(c for c, _ in parts.values()), sum(t for _, t in parts.values())
        conn.execute("INSERT INTO receipts VALUES (?, ?, ?, ?, ?, ?)",
                     (ident, message["point"], message["shop"], message["day"], total, tax))
        conn.executemany("INSERT INTO taxes VALUES (?, ?, ?, ?)",
                         [(ident, percent, c, t) for percent, (c, t) in sorted(parts.items())])
    log.info("receipt printed receipt=%s point=%s cents=%d vat=%d", ident, message["point"], total, tax)
    return ident
