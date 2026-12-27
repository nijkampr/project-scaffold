"""The share of each supplier in the boxes of a day."""
import logging

from settlement_worker.meal_shares import store

log = logging.getLogger("share")


def lines_of(conn, box, portions, day):
    """{sku: packs} of one box on a day. The lines are written for two."""
    found = {}
    for row in conn.execute("SELECT sku, packs FROM recipe WHERE box = ? AND portions = 2 AND from_day <= ? AND (until_day "
                            "IS NULL OR until_day > ?) ORDER BY sku", (box, day, day)):
        found[row["sku"]] = found.get(row["sku"], 0) + row["packs"] * portions // 2
    return found


def run(conn, day, made_on):
    """A share for each ingredient of the orders of a day that have none yet. Returns the ids."""
    orders = conn.execute("SELECT * FROM orders WHERE day = ? AND state = 'ok' AND id NOT IN (SELECT order_id FROM shares) "
                          "ORDER BY id", (day,)).fetchall()
    made = []
    with conn:
        for order in orders:
            for sku, packs in sorted(lines_of(conn, order["box"], order["portions"], day).items()):
                article = conn.execute("SELECT * FROM products WHERE sku = ?", (sku,)).fetchone()
                if not article["supplier"]:
                    continue  # bought outright
                cents = packs * article["cost_cents"]
                ident = store.add(conn, order["id"], sku, article["supplier"], cents, "share", made_on)
                log.info("share made share=%s order=%s sku=%s supplier=%s cents=%d", ident, order["id"], sku,
                         article["supplier"], cents)
                made.append(ident)
    return made
