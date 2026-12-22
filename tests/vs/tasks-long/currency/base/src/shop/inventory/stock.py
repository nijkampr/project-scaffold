"""Stock on hand: the sum of the movements.

It can be below zero, which means more is sold than has come in.
"""
from .. import dates
from ..catalog import products
from ..db.connect import transaction
from . import movements


def on_hand(conn, sku):
    product = products.get(conn, sku)
    row = conn.execute(
        "SELECT SUM(qty) FROM stock_movements WHERE product_id = ?", (product["id"],)).fetchone()
    return row[0] or 0


def count(conn, sku, counted, date):
    """Set the stock to what was counted on the shelf."""
    dates.check(date)
    product = products.get(conn, sku)
    with transaction(conn):
        difference = counted - on_hand(conn, sku)
        movements.book(conn, product["id"], difference, "count", product["id"], date)
    return difference


def all_stock(conn):
    """Every product with its stock, by SKU."""
    return [
        {"sku": row["sku"], "name": row["name"], "on_hand": on_hand(conn, row["sku"])}
        for row in products.all_products(conn)
    ]


def backorders(conn):
    """The products of which more is sold than there is."""
    return [row for row in all_stock(conn) if row["on_hand"] < 0]
