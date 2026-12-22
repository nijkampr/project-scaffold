"""The sheet to take along when counting the shelves. It has no amounts."""
from ..catalog import products
from ..inventory import counts
from . import layout


def render(conn, cfg, count_id):
    """Every product on sale with room to write the quantity."""
    count = counts.get(conn, count_id)
    text = ["%s - count sheet %d of %s" % (cfg.shop_name, count["id"], count["date"]), ""]
    rows = [["Item", "Description", "Counted"]]
    for product in products.all_products(conn):
        if not product["retired"]:
            rows.append([product["sku"], product["name"], "______"])
    text.extend(layout.columns(rows))
    return "\n".join(text)
