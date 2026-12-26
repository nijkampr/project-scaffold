"""The price of an order: the shelf price of each thing, less what the deals take off."""
import logging

log = logging.getLogger("price")


def discount(deal, units, each):
    """Cents that a deal takes off a line of that many units."""
    if deal is None:
        return 0
    if deal["kind"] == "off":
        return each * deal["percent"] // 100 * units
    return units // deal["buy"] * (deal["buy"] - deal["pay"]) * each


def price(conn, order_no, basket, day):
    """Writes the lines of an order. basket: {sku: units}, all the order holds."""
    goods = off = 0
    for sku, units in sorted(basket.items()):
        each = conn.execute("SELECT cents FROM products WHERE sku = ?", (sku,)).fetchone()["cents"]
        deal = conn.execute("SELECT * FROM deals WHERE sku = ? AND first_day <= ? AND last_day >= ?",
                            (sku, day, day)).fetchone()
        less = discount(deal, units, each)
        conn.execute("INSERT OR REPLACE INTO lines VALUES (?, ?, ?, ?, ?, ?)",
                     (order_no, sku, units, each, less, deal["id"] if deal else None))
        goods, off = goods + units * each, off + less
    log.info("order priced order=%s day=%s goods=%d discount=%d", order_no, day, goods, off)


def place(conn, order_no, shop, basket, at, delivery_day):
    """A new order."""
    with conn:
        conn.execute("INSERT INTO orders VALUES (?, ?, ?, ?, 'open', NULL, NULL)", (order_no, shop, at, delivery_day))
        price(conn, order_no, basket, at[:10])


def add(conn, order_no, extra, at):
    """More for an order that was not charged yet. extra: {sku: units}."""
    day = conn.execute("SELECT placed_at FROM orders WHERE order_no = ?", (order_no,)).fetchone()["placed_at"][:10]
    with conn:
        log.info("order changed order=%s units=%d", order_no, sum(extra.values()))
        for sku, units in sorted(extra.items()):
            each = conn.execute("SELECT cents FROM products WHERE sku = ?", (sku,)).fetchone()["cents"]
            deal = conn.execute("SELECT * FROM deals WHERE sku = ? AND first_day <= ? AND last_day >= ?",
                                (sku, day, day)).fetchone()
            line = conn.execute("SELECT * FROM lines WHERE order_no = ? AND sku = ?", (order_no, sku)).fetchone()
            conn.execute("INSERT OR REPLACE INTO lines VALUES (?, ?, ?, ?, ?, ?)", (
                order_no, sku, units + (line["units"] if line else 0), each,
                discount(deal, units, each) + (line["discount_cents"] if line else 0), deal["id"] if deal else None))


def charge(conn, day):
    """Takes the money of the orders that are delivered on that day or before. Returns the order numbers."""
    rows = conn.execute("SELECT order_no FROM orders WHERE state = 'open' AND delivery_day <= ? ORDER BY order_no",
                        (day,)).fetchall()
    with conn:
        for row in rows:
            cents = conn.execute("SELECT SUM(units * each_cents - discount_cents) FROM lines WHERE order_no = ?",
                                 (row["order_no"],)).fetchone()[0] or 0
            conn.execute("UPDATE orders SET state = 'charged', paid_cents = ?, charged_on = ? WHERE order_no = ?",
                         (cents, day, row["order_no"]))
            log.info("order charged order=%s cents=%d", row["order_no"], cents)
    return [row["order_no"] for row in rows]
