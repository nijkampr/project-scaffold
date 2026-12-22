"""What is sent to a supplier to order goods: items and quantities.

It has no prices: the supplier invoices at the prices of the day.
"""
from ..errors import require
from ..inventory import reorder
from ..catalog import products
from ..purchasing import suppliers
from . import layout


def rows(conn, cfg, supplier_id):
    """Quantity, SKU and name of what to order from this supplier."""
    result = []
    for item in reorder.proposals(conn, cfg):
        product = products.get(conn, item["sku"])
        if product["supplier_id"] == supplier_id:
            result.append([str(item["order"]), item["sku"], product["name"]])
    return result


def render(conn, cfg, supplier_id):
    supplier = suppliers.get(conn, supplier_id)
    wanted = rows(conn, cfg, supplier_id)
    require(wanted, "nothing has to be ordered from supplier %d" % supplier_id)
    text = layout.letter_head(cfg, "Purchase order to %s" % supplier["name"])
    text.append("")
    text.extend(layout.columns([["Qty", "Item", "Description"]] + wanted, right=(0,)))
    text.extend(layout.footer(cfg))
    return "\n".join(text)
