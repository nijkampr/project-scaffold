"""Packing slips. They list what goes in the box and show no amounts."""
from ..customers import addresses, customers
from ..orders import create, totals


def render(conn, cfg, order_id):
    """The text of the packing slip of a confirmed order."""
    order = create.confirmed(conn, order_id)
    customer = customers.get(conn, order["customer_id"])
    text = ["%s - packing slip for order %d" % (cfg.shop_name, order_id), customer["name"]]
    if order["address_id"]:
        text.extend(addresses.lines(addresses.get(conn, order["address_id"])))
    text.append("")
    units = 0
    for line in totals.order_lines(conn, order_id):
        if line["kind"] != "goods":
            continue
        units += line["qty"]
        text.append("%5d x %-12s %s" % (line["qty"], line["sku"], line["description"]))
    text.append("")
    text.append("Units: %d" % units)
    return "\n".join(text)
