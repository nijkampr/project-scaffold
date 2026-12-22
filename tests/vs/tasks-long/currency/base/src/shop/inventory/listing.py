"""Stock and its movements as text for the command line."""
from ..catalog import products
from . import movements, stock


def render_stock(conn, sku=None):
    """One line per product with its stock, or one product."""
    if sku is not None:
        product = products.get(conn, sku)
        return "%s  %d  %s" % (product["sku"], stock.on_hand(conn, sku), product["name"])
    rows = stock.all_stock(conn)
    if not rows:
        return "No products."
    return "\n".join(
        "%s  %d  %s" % (row["sku"], row["on_hand"], row["name"]) for row in rows)


def render_movements(conn, sku):
    """The movements of one product in the order they were booked."""
    product = products.get(conn, sku)
    rows = movements.for_product(conn, product["id"])
    if not rows:
        return "No movements."
    return "\n".join(
        "%s  %+d  %s  %s" % (product["sku"], row["qty"], row["reason"], row["date"])
        for row in rows)


def render_backorders(conn):
    rows = stock.backorders(conn)
    if not rows:
        return "No backorders."
    return "\n".join("%s  %d  %s" % (row["sku"], row["on_hand"], row["name"]) for row in rows)
