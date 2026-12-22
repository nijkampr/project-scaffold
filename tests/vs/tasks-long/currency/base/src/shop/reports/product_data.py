"""Reports on the catalog: price changes and categories."""
from .. import dates
from ..money import format_amount

NO_CATEGORY = "(none)"


def price_change_rows(conn, start, end):
    """Every change of price made in the period, by day and then SKU.

    Changes without a day, the first price among them, are not listed.
    """
    dates.check_range(start, end)
    rows = conn.execute(
        """SELECT p.sku, h.price_cents, h.date FROM price_history h
           JOIN products p ON p.id = h.product_id
           ORDER BY h.id""")
    before = {}
    result = []
    for row in rows:
        old = before.get(row["sku"])
        before[row["sku"]] = row["price_cents"]
        if old is None or row["date"] is None or not start <= row["date"] <= end:
            continue
        result.append({"date": row["date"], "sku": row["sku"], "old_cents": old,
                       "new_cents": row["price_cents"]})
    return sorted(result, key=lambda item: (item["date"], item["sku"]))


def category_rows(conn):
    """Products and units on hand per category, by name."""
    rows = conn.execute(
        """SELECT p.id, c.name AS category, COALESCE(SUM(m.qty), 0) AS on_hand
           FROM products p
           LEFT JOIN categories c ON c.id = p.category_id
           LEFT JOIN stock_movements m ON m.product_id = p.id
           GROUP BY p.id, c.name ORDER BY p.id""")
    result = {}
    for row in rows:
        name = row["category"] or NO_CATEGORY
        item = result.setdefault(name, {"category": name, "products": 0, "on_hand": 0})
        item["products"] += 1
        item["on_hand"] += row["on_hand"]
    return [result[name] for name in sorted(result)]


def render_price_changes(items):
    if not items:
        return "No price changes."
    return "\n".join(
        "%s  %s  %s -> %s" % (row["date"], row["sku"], format_amount(row["old_cents"]),
                              format_amount(row["new_cents"]))
        for row in items)


def render_categories(items):
    if not items:
        return "No products."
    return "\n".join(
        "%s  products %d  on hand %d" % (row["category"], row["products"], row["on_hand"])
        for row in items)
