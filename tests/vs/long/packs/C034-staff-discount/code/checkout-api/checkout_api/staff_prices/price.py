"""What of an order counts for the staff discount."""
import logging

log = logging.getLogger("price")

# Articles that get no discount.
EXCLUDED = ("SKU-ALC", "SKU-TOB", "SKU-INF")


def price(conn, staff_conn, order):
    """order: {order, at, lines: [{sku, group, cents}]} with the key staff when it is on a staff account, and for_day.
    Returns the rows it made."""
    ident, who = order["order"], order.get("staff")
    person = who and staff_conn.execute("SELECT state FROM staff WHERE id = ?", (who,)).fetchone()
    entitled = int(bool(person) and person["state"] == "active")
    log.info("order priced order=%s staff=%s for=%s entitled=%d", ident, who or "none", order.get("for_day", "-"), entitled)
    if not who:
        return []
    with conn:
        for number, line in enumerate(order["lines"], 1):
            eligible = int(not line["sku"].startswith(EXCLUDED))
            conn.execute("INSERT OR IGNORE INTO priced VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                         (ident, number, who, line["sku"], line["cents"], eligible, entitled, order["at"]))
            log.info("line priced order=%s line=%d sku=%s group=%s cents=%d eligible=%d", ident, number, line["sku"],
                     line["group"], line["cents"], eligible)
    return conn.execute("SELECT * FROM priced WHERE order_no = ? ORDER BY line", (ident,)).fetchall()
