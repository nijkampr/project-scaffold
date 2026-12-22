"""What the goods in stock are worth at today's selling price.

This is product data only: no order or invoice is read.
"""
from ..money import format_amount


def rows(conn):
    """Stock on hand and its value per product, by SKU."""
    result = conn.execute(
        """SELECT p.sku, p.name, p.price_cents, c.name AS category,
                  COALESCE(SUM(m.qty), 0) AS on_hand
           FROM products p
           LEFT JOIN categories c ON c.id = p.category_id
           LEFT JOIN stock_movements m ON m.product_id = p.id
           GROUP BY p.id, p.sku, p.name, p.price_cents, c.name
           ORDER BY p.sku""").fetchall()
    items = []
    for row in result:
        item = dict(row)
        item["value_cents"] = max(row["on_hand"], 0) * row["price_cents"]
        items.append(item)
    return items


def total(items):
    return sum(item["value_cents"] for item in items)


def render(items):
    text = [
        "%s  %d on hand  value %s" % (row["sku"], row["on_hand"], format_amount(row["value_cents"]))
        for row in items
    ]
    text.append("Total value %s" % format_amount(total(items)))
    return "\n".join(text)
