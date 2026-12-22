"""Products, price lists and categories as text for the command line."""
from ..money import format_amount
from . import categories, prices, products


def _line(sku, name, price_cents, category):
    text = "%s  %s  %s" % (sku, name, format_amount(price_cents))
    if category:
        text += "  %s" % category
    return text


def render_products(conn, retired=False):
    """The products on sale, by SKU; with `retired` the others too."""
    rows = [row for row in products.all_products(conn) if retired or not row["retired"]]
    if not rows:
        return "No products."
    return "\n".join(
        _line(row["sku"], row["name"], row["price_cents"], row["category"])
        + ("  (retired)" if row["retired"] else "")
        for row in rows)


def render_product(conn, sku):
    """The record of one product."""
    row = products.get(conn, sku)
    text = ["%s: %s" % (row["sku"], row["name"]),
            "Price: %s" % format_amount(row["price_cents"])]
    if row["category"]:
        text.append("Category: %s" % row["category"])
    if row["reorder_level"] is not None:
        text.append("Reorder level: %d" % row["reorder_level"])
    if row["supplier_id"] is not None:
        text.append("Supplier: %d" % row["supplier_id"])
    if row["retired"]:
        text.append("Retired")
    return "\n".join(text)


def render_history(conn, sku):
    """Every price change of a product; `-` where no day was given."""
    return "\n".join(
        "%s  %s" % (day or "-", format_amount(cents))
        for day, cents in prices.dated_history(conn, sku))


def render_price_list(conn, date):
    """What each product on sale cost on a day."""
    text = ["Price list of %s" % date]
    for row in products.all_products(conn):
        if row["retired"]:
            continue
        price = prices.price_on(conn, row["sku"], date)
        if price is not None:
            text.append(_line(row["sku"], row["name"], price, row["category"]))
    return "\n".join(text)


def render_categories(conn):
    rows = categories.all_categories(conn)
    if not rows:
        return "No categories."
    return "\n".join("%s  %d products" % (row["name"], row["products"]) for row in rows)
