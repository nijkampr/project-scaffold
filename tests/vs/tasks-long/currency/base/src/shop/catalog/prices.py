"""Price changes.

The price on the product is the current one. Every price a product has had is
kept in price_history. Lines that are already on an order keep their price.
"""
from ..db.connect import insert, transaction
from ..errors import found, require


def record(conn, product_id, price_cents):
    insert(conn, "price_history", {"product_id": product_id, "price_cents": price_cents})


def change(conn, sku, price_cents):
    """Set a new price for a product."""
    require(price_cents >= 0, "a price cannot be negative")
    row = conn.execute("SELECT id FROM products WHERE sku = ?", (sku,)).fetchone()
    product = found(row, "product", sku)
    with transaction(conn):
        conn.execute(
            "UPDATE products SET price_cents = ? WHERE id = ?", (price_cents, product["id"]))
        record(conn, product["id"], price_cents)


def history(conn, sku):
    """The prices a product has had, oldest first."""
    row = conn.execute("SELECT id FROM products WHERE sku = ?", (sku,)).fetchone()
    product = found(row, "product", sku)
    rows = conn.execute(
        "SELECT price_cents FROM price_history WHERE product_id = ? ORDER BY id",
        (product["id"],)).fetchall()
    return [entry["price_cents"] for entry in rows]


def raise_category(conn, category, basis_points):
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
                   row["price_cents"] + percent_of(row["price_cents"], basis_points))
    return [row["sku"] for row in rows]
