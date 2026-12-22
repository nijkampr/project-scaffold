"""What has to be bought again."""
from ..catalog import products
from ..money import format_amount
from ..purchasing import suppliers
from . import stock


def level_for(cfg, product):
    """The reorder level of a product, or the one from the configuration."""
    if product["reorder_level"] is None:
        return cfg.reorder_level
    return product["reorder_level"]


def rows(conn, cfg):
    """Products below their reorder level with the number missing."""
    result = []
    for product in products.all_products(conn):
        if product["retired"]:
            continue
        level = level_for(cfg, product)
        have = stock.on_hand(conn, product["sku"])
        if have < level:
            result.append({"sku": product["sku"], "on_hand": have, "level": level,
                           "short": level - have})
    return result


def last_price(conn, supplier_id, product_id):
    """The unit price on the newest invoice of the supplier, with its currency."""
    return conn.execute(
        """SELECT i.currency, l.unit_cents
           FROM purchase_lines l JOIN purchase_invoices i ON i.id = l.invoice_id
           WHERE i.supplier_id = ? AND l.product_id = ?
           ORDER BY i.date DESC, i.id DESC, l.line_no DESC LIMIT 1""",
        (supplier_id, product_id)).fetchone()


def proposals(conn, cfg):
    """What to order, how much and from whom.

    The quantity fills the stock up to `stock.order_up_to`, or to the reorder
    level when that is higher.
    """
    result = []
    for row in rows(conn, cfg):
        product = products.get(conn, row["sku"])
        item = dict(row)
        item["order"] = max(cfg.order_up_to, row["level"]) - row["on_hand"]
        item["supplier"] = None
        item["currency"] = None
        item["unit_cents"] = None
        if product["supplier_id"] is not None:
            item["supplier"] = suppliers.get(conn, product["supplier_id"])["name"]
            last = last_price(conn, product["supplier_id"], product["id"])
            if last is not None:
                item["currency"] = last["currency"]
                item["unit_cents"] = last["unit_cents"]
        result.append(item)
    return result


def render(items):
    """The text of `stock reorder`."""
    if not items:
        return "Nothing to reorder."
    text = []
    for item in items:
        line = "%s  on hand %d  level %d  order %d  %s" % (
            item["sku"], item["on_hand"], item["level"], item["order"],
            item["supplier"] or "no supplier")
        if item["unit_cents"] is not None:
            line += "  last %s" % format_amount(item["unit_cents"], item["currency"])
        text.append(line)
    return "\n".join(text)
