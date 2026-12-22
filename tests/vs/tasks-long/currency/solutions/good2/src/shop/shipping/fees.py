"""The shipping fee.

The fee is added as a line of kind `shipping` when an order is confirmed. It
is not charged when the net value of the goods is above the threshold. Fee and
threshold are set in EUR; the line is in the currency of the order.
"""
from .. import fx
from ..orders import lines, totals

DESCRIPTION = "Shipping"


def fee_for(cfg, goods_net_cents):
    """The fee in EUR for goods of this net EUR value, 0 when shipping is free."""
    threshold = cfg.free_above_cents
    if threshold is not None and goods_net_cents > threshold:
        return 0
    return cfg.shipping_fee_cents


def add_fee_line(conn, cfg, order_id):
    """Add the shipping line to an order when a fee is due."""
    fee = fee_for(cfg, totals.shop_goods_net(conn, order_id))
    fee = fx.from_shop(fee, totals.rate_of(conn, order_id))
    if fee == 0:
        return None
    return lines.insert_line(conn, order_id, None, DESCRIPTION, 1, fee, cfg.vat_bp,
                             kind="shipping")
