"""The pick list of a day, what was not there, and the counts of the shelf."""
import logging

from checkout_api.meal_packing import store

log = logging.getLogger("pick")


def lines_of(conn, box, portions, day):
    """{sku: packs} of one box on a day. The lines are written for two."""
    found = {}
    for row in conn.execute("SELECT sku, packs FROM recipe WHERE box = ? AND from_day <= ? AND (until_day IS NULL OR "
                            "until_day > ?) ORDER BY sku", (box, day, day)):
        found[row["sku"]] = found.get(row["sku"], 0) + row["packs"] * portions // 2
    return found


def plan(conn, day, at):
    """The picks of the orders of a day that have none yet, and the stock they take. Returns the number of orders."""
    orders = conn.execute("SELECT * FROM orders WHERE day = ? AND state = 'ok' AND id NOT IN (SELECT order_id FROM picks) "
                          "ORDER BY id", (day,)).fetchall()
    with conn:
        for order in orders:
            for sku, packs in sorted(lines_of(conn, order["box"], order["portions"], day).items()):
                conn.execute("INSERT INTO picks VALUES (?, ?, ?, ?)", (order["id"], sku, packs, day))
                store.move(conn, sku, at, -packs, "pick", order["id"])
                log.info("planned order=%s sku=%s packs=%d", order["id"], sku, packs)
    return len(orders)


def miss(conn, order, name, day, at):
    """The picker found nothing on the shelf: what was taken for the order goes back. Returns the sku, or None."""
    row = conn.execute("SELECT p.sku, p.packs FROM picks p JOIN products n USING (sku) WHERE p.order_id = ? AND n.name = ? "
                       "ORDER BY p.sku", (order, name)).fetchone()
    if row is None or conn.execute("SELECT 1 FROM missing WHERE order_id = ? AND sku = ?", (order, row["sku"])).fetchone():
        return None
    with conn:
        conn.execute("INSERT INTO missing VALUES (?, ?, ?, ?)", (order, row["sku"], name, day))
        store.move(conn, row["sku"], at, row["packs"], "missing", order)
    log.info("missing order=%s sku=%s", order, row["sku"])
    return row["sku"]


def count(conn, sku, packs, at):
    """A count of the shelf. Books the difference between what is there and what the system says."""
    with conn:
        difference = packs - store.level(conn, sku)
        store.move(conn, sku, at, difference, "count", "count")
    log.info("shelf counted sku=%s packs=%d difference=%d", sku, packs, difference)
    return difference
