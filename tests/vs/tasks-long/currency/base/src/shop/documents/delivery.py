"""The delivery note that travels with the goods. It has no amounts."""
from ..orders import create, totals
from . import layout


def goods_rows(conn, order_id):
    """Quantity, SKU and description of every goods line."""
    return [
        [str(line["qty"]), line["sku"], line["description"]]
        for line in totals.order_lines(conn, order_id) if line["kind"] == "goods"
    ]


def render(conn, cfg, order_id):
    """The text of the delivery note of a confirmed order."""
    order = create.confirmed(conn, order_id)
    text = layout.letter_head(cfg, "Delivery note for order %d" % order_id)
    text.append("Date: %s" % order["confirm_date"])
    if order["reference"]:
        text.append("Reference: %s" % order["reference"])
    text.append("")
    text.extend(layout.recipient(conn, order["customer_id"], order["address_id"]))
    text.append("")
    rows = [["Qty", "Item", "Description"]] + goods_rows(conn, order_id)
    text.extend(layout.columns(rows, right=(0,)))
    text.append("")
    text.extend(layout.signature("Received by", "Date"))
    text.extend(layout.footer(cfg))
    return "\n".join(text)
