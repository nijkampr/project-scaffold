"""A rate as the product office sets it."""
import logging

from checkout_api.vat_rates import store

log = logging.getLogger("rates")


def take(conn, message):
    """Keeps a rate. message: {"sku", "name", "percent", "day"}. Returns the id of the change."""
    with conn:
        conn.execute("INSERT OR IGNORE INTO products VALUES (?, ?, ?)",
                     (message["sku"], message["name"], message["percent"]))
        conn.execute("UPDATE products SET percent = ? WHERE sku = ?", (message["percent"], message["sku"]))
        ident = store.next_id(conn, "changes", "VC")
        conn.execute("INSERT INTO changes VALUES (?, ?, ?, ?)",
                     (ident, message["sku"], message["percent"], message["day"]))
    log.info("rate set change=%s sku=%s percent=%d day=%s", ident, message["sku"], message["percent"], message["day"])
    return ident
