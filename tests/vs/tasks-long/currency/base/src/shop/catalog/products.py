"""The products the shop sells. A price is in EUR and excludes VAT."""
import re

from ..db.connect import insert, transaction
from ..errors import found, require
from ..purchasing import suppliers
from . import categories, prices

_SKU = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,29}$")

_SELECT = """SELECT p.id, p.sku, p.name, p.price_cents, p.category_id, p.reorder_level,
                    p.retired, p.supplier_id, c.name AS category
             FROM products p LEFT JOIN categories c ON c.id = p.category_id"""


def add(conn, sku, name, price_cents, category=None, reorder_level=None):
    """Add a product and return its id."""
    require(_SKU.match(sku or "") is not None, "not a valid SKU: %r" % sku)
    require(sku != "shipping", "the SKU shipping is taken by the shipping line")
    require((name or "").strip() != "", "a product needs a name")
    require(price_cents >= 0, "a price cannot be negative")
    require(reorder_level is None or reorder_level >= 0, "a reorder level cannot be negative")
    require(find(conn, sku) is None, "there is already a product %s" % sku)
    with transaction(conn):
        category_id = None
        if category is not None:
            category_id = categories.ensure(conn, category)
        product_id = insert(conn, "products", {
            "sku": sku,
            "name": name.strip(),
            "price_cents": price_cents,
            "category_id": category_id,
            "reorder_level": reorder_level,
        })
        prices.record(conn, product_id, price_cents)
    return product_id


def find(conn, sku):
    """The product with this SKU, or None."""
    return conn.execute(_SELECT + " WHERE p.sku = ?", (sku,)).fetchone()


def get(conn, sku):
    """The product with this SKU; NotFound when there is none."""
    return found(find(conn, sku), "product", sku)


def get_by_id(conn, product_id):
    row = conn.execute(_SELECT + " WHERE p.id = ?", (product_id,)).fetchone()
    return found(row, "product", product_id)


def all_products(conn):
    """Every product, by SKU."""
    return conn.execute(_SELECT + " ORDER BY p.sku").fetchall()


def set_category(conn, sku, category):
    product = get(conn, sku)
    with transaction(conn):
        category_id = None
        if category is not None:
            category_id = categories.ensure(conn, category)
        conn.execute(
            "UPDATE products SET category_id = ? WHERE id = ?", (category_id, product["id"]))


def set_reorder_level(conn, sku, level):
    require(level is None or level >= 0, "a reorder level cannot be negative")
    product = get(conn, sku)
    conn.execute("UPDATE products SET reorder_level = ? WHERE id = ?", (level, product["id"]))


def rename(conn, sku, name):
    """Change the name of a product. Lines of orders keep the old description."""
    require((name or "").strip() != "", "a product needs a name")
    product = get(conn, sku)
    conn.execute("UPDATE products SET name = ? WHERE id = ?", (name.strip(), product["id"]))


def require_sold(product):
    """Refuse a product that has been retired."""
    require(not product["retired"], "product %s is no longer sold" % product["sku"])


def retire(conn, sku):
    """Stop selling a product. Its record, lines and stock stay."""
    product = get(conn, sku)
    require(not product["retired"], "product %s is already retired" % sku)
    conn.execute("UPDATE products SET retired = 1 WHERE id = ?", (product["id"],))


def restore(conn, sku):
    product = get(conn, sku)
    require(product["retired"], "product %s is not retired" % sku)
    conn.execute("UPDATE products SET retired = 0 WHERE id = ?", (product["id"],))


def set_supplier(conn, sku, supplier_id):
    """Choose who the product is normally bought from."""
    product = get(conn, sku)
    suppliers.get(conn, supplier_id)
    conn.execute(
        "UPDATE products SET supplier_id = ? WHERE id = ?", (supplier_id, product["id"]))
