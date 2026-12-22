"""Loyalty points.

One point for every whole EUR 1.00 of net goods value on confirmed orders,
less the net value of what was returned. Points are worked out from the orders
when they are asked for; nothing is stored.
"""
from .. import fx
from ..orders import totals
from . import customers

CENTS_PER_POINT = 100


def _net_bought(conn, customer_id):
    rows = conn.execute(
        """SELECT l.qty, l.unit_cents, l.discount_bp, l.vat_bp, o.fx_ppm
           FROM order_lines l JOIN orders o ON o.id = l.order_id
           WHERE o.customer_id = ? AND o.status = 'confirmed' AND l.kind = 'goods'
           ORDER BY l.id""", (customer_id,)).fetchall()
    return totals.add_up_shop(rows)["net_cents"]


def _net_returned(conn, customer_id):
    rows = conn.execute(
        """SELECT r.net_cents, o.fx_ppm
           FROM return_lines r
           JOIN returns ret ON ret.id = r.return_id
           JOIN orders o ON o.id = ret.order_id
           WHERE o.customer_id = ? ORDER BY r.id""", (customer_id,)).fetchall()
    return sum(fx.to_shop(row["net_cents"], row["fx_ppm"]) for row in rows)


def points(conn, customer_id):
    """The number of points a customer has."""
    customers.get(conn, customer_id)
    net = _net_bought(conn, customer_id) - _net_returned(conn, customer_id)
    return max(net, 0) // CENTS_PER_POINT
