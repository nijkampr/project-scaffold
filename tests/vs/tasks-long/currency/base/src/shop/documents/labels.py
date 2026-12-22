"""Address labels for the boxes of an order."""
from ..errors import require
from ..orders import create
from . import layout

MAX_BOXES = 50


def render(conn, cfg, order_id, boxes=1):
    """One label per box, separated by a line."""
    order = create.confirmed(conn, order_id)
    require(0 < boxes <= MAX_BOXES, "boxes must be from 1 to %d" % MAX_BOXES)
    address = layout.recipient(conn, order["customer_id"], order["address_id"])
    labels = []
    for number in range(1, boxes + 1):
        text = list(address)
        text.append("")
        text.append("From: %s" % cfg.shop_name)
        text.append("Order %d  Box %d of %d" % (order_id, number, boxes))
        labels.append("\n".join(text))
    return ("\n" + layout.rule() + "\n").join(labels)
