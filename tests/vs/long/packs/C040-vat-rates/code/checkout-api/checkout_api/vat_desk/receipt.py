"""The receipt of an order that was taken by phone."""
import logging

log = logging.getLogger("desk")


def vat_of(cents, percent):
    """The tax inside an amount that has it in: to the cent, half a cent up."""
    return (2 * cents * percent + 100 + percent) // (2 * (100 + percent))


def _next(conn, column, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(%s, 4) AS INTEGER)), 0) + 1 FROM lines" % column).fetchone()[0])


def make(conn, rates, message):
    """Makes the receipt of a phone order, once. message: {"order", "day", "lines": [{"sku", "qty", "cents"}]}.
    Returns the id of the receipt, or nothing when the order has one."""
    if conn.execute("SELECT 1 FROM lines WHERE order_no = ?", (message["order"],)).fetchone():
        return None
    with conn:
        receipt, total, tax = _next(conn, "receipt", "VD"), 0, 0
        for item in message["lines"]:
            ident = _next(conn, "id", "VE")
            product = rates.execute("SELECT percent FROM products WHERE sku = ?", (item["sku"],)).fetchone()
            vat = vat_of(item["cents"], product["percent"])
            conn.execute("INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
                ident, receipt, message["order"], "phone", item["sku"], item["qty"], item["cents"], product["percent"], vat,
                message["day"]))
            total, tax = total + item["cents"], tax + vat
            log.info("line taxed line=%s receipt=%s order=%s sku=%s cents=%d percent=%d vat=%d", ident, receipt,
                     message["order"], item["sku"], item["cents"], product["percent"], vat)
    log.info("receipt made receipt=%s order=%s cents=%d vat=%d", receipt, message["order"], total, tax)
    return receipt
