"""The receipt of an order."""
import logging

log = logging.getLogger("receipts")


def vat_of(cents, percent):
    """The tax inside an amount that has it in: to the cent, half a cent up."""
    return (2 * cents * percent + 100 + percent) // (2 * (100 + percent))


def rate_of(rates, sku, day):
    """The rate that holds for a product on a day. rates: the store of vat_rates."""
    row = rates.execute("SELECT percent FROM changes WHERE sku = ? AND day < ? ORDER BY day DESC, id DESC LIMIT 1",
                        (sku, day)).fetchone()
    if row is None:
        row = rates.execute("SELECT percent FROM products WHERE sku = ?", (sku,)).fetchone()
    return row["percent"]


def _next(conn, column, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(%s, 4) AS INTEGER)), 0) + 1 FROM lines" % column).fetchone()[0])


def make(conn, rates, message):
    """Makes the receipt of an order, once. message: {"order", "shop", "day", "lines": [{"sku", "qty", "cents"}]}.
    Returns the id of the receipt, or nothing when the order has one."""
    if conn.execute("SELECT 1 FROM lines WHERE order_no = ?", (message["order"],)).fetchone():
        log.info("order has a receipt order=%s", message["order"])
        return None
    with conn:
        receipt, total, tax = _next(conn, "receipt", "VR"), 0, 0
        for item in message["lines"]:
            ident = _next(conn, "id", "VL")
            percent = rate_of(rates, item["sku"], message["day"])
            vat = vat_of(item["cents"], percent)
            conn.execute("INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
                ident, receipt, message["order"], message["shop"], item["sku"], item["qty"], item["cents"], percent, vat,
                message["day"]))
            total, tax = total + item["cents"], tax + vat
            log.info("line taxed line=%s receipt=%s order=%s sku=%s cents=%d percent=%d vat=%d", ident, receipt,
                     message["order"], item["sku"], item["cents"], percent, vat)
    log.info("receipt made receipt=%s order=%s cents=%d vat=%d", receipt, message["order"], total, tax)
    return receipt
