"""The shipping fee.

The fee is added as a line of kind `shipping` when an order is confirmed. It
is not charged when the net value of the goods is above the threshold.
"""
from .. import fx
from ..orders import create, lines, totals

DESCRIPTION = "Shipping"


def fee_for(cfg, goods_net_cents):
    """The fee in EUR for goods of this net value in EUR, 0 when shipping is free."""
    threshold = cfg.free_above_cents
    if threshold is not None and goods_net_cents > threshold:
        return 0
    return cfg.shipping_fee_cents


def add_fee_line(conn, cfg, order_id):
    """Add the shipping line to an order when a fee is due."""
    fee = fee_for(cfg, totals.add_up([line for line in totals.order_lines(conn, order_id) if line["kind"] == "goods"])["net_cents"])
    if fee == 0:
        return None
    ppm = create.get(conn, order_id)["fx_ppm"]
    return lines.insert_line(conn, order_id, None, DESCRIPTION, 1, fx.from_shop(fee, ppm),
                             cfg.vat_bp, kind="shipping")
