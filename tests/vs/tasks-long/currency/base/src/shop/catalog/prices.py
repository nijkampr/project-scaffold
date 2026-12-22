"""Price changes.

The price on the product is the current one. Every price a product has had is
kept in price_history. Lines that are already on an order keep their price.
"""
from .. import dates
from ..db.connect import insert, transaction
from ..errors import found, require


def record(conn, product_id, price_cents, date=None):
    insert(conn, "price_history",
           {"product_id": product_id, "price_cents": price_cents, "date": date})


def change(conn, sku, price_cents, date=None):
    """Set a new price for a product; `date` is the day of the change."""
    if date is not None:
        dates.check(date)
    require(price_cents >= 0, "a price cannot be negative")
    row = conn.execute("SELECT id FROM products WHERE sku = ?", (sku,)).fetchone()
    product = found(row, "product", sku)
    with transaction(conn):
        conn.execute(
            "UPDATE products SET price_cents = ? WHERE id = ?", (price_cents, product["id"]))
        record(conn, product["id"], price_cents, date)


def history(conn, sku):
    """The prices a product has had, oldest first."""
    row = conn.execute("SELECT id FROM products WHERE sku = ?", (sku,)).fetchone()
    product = found(row, "product", sku)
    rows = conn.execute(
        "SELECT price_cents FROM price_history WHERE product_id = ? ORDER BY id",
        (product["id"],)).fetchall()
    return [entry["price_cents"] for entry in rows]


def raise_category(conn, category, basis_points, date=None):
    """Raise every price of a category by a percentage, product by product."""
    from ..money import percent_of

    require(basis_points > 0, "the percentage must be above zero")
    rows = conn.execute(
        """SELECT p.sku, p.price_cents FROM products p
           JOIN categories c ON c.id = p.category_id
           WHERE c.name = ? ORDER BY p.sku""", (category,)).fetchall()
    with transaction(conn):
        for row in rows:
            change(conn, row["sku"],
                   row["price_cents"] + percent_of(row["price_cents"], basis_points), date)
    return [row["sku"] for row in rows]


def dated_history(conn, sku):
    """The prices a product has had as (day or None, price), oldest first."""
    row = conn.execute("SELECT id FROM products WHERE sku = ?", (sku,)).fetchone()
    product = found(row, "product", sku)
    rows = conn.execute(
        "SELECT date, price_cents FROM price_history WHERE product_id = ? ORDER BY id",
        (product["id"],)).fetchall()
    return [(entry["date"], entry["price_cents"]) for entry in rows]


def price_on(conn, sku, date):
    """The price of the last change made on or before the day, or None.

    A change without a day counts for every day.
    """
    dates.check(date)
    price = None
    for day, cents in dated_history(conn, sku):
        if day is None or day <= date:
            price = cents
    return price
