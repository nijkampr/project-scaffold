"""Loyalty points.

One point for every whole EUR 1.00 of net goods value on confirmed orders,
less the net value of what was returned. Orders in another currency count with
their value in EUR. Points are worked out from the orders
when they are asked for; nothing is stored.
"""
from ..orders import totals
from ..returns import values
from . import customers

CENTS_PER_POINT = 100


def _net_bought(conn, customer_id):
    rows = conn.execute(
        """SELECT l.qty, l.unit_cents, l.discount_bp, l.vat_bp, o.fx_ppm
           FROM order_lines l JOIN orders o ON o.id = l.order_id
           WHERE o.customer_id = ? AND o.status = 'confirmed' AND l.kind = 'goods'
           ORDER BY l.id""", (customer_id,)).fetchall()
    return sum(totals.shop_line_amounts(row, row["fx_ppm"])["net_cents"] for row in rows)


def _net_returned(conn, customer_id):
    return sum(line["shop_net_cents"] for line in values.lines(conn)
               if line["customer_id"] == customer_id)


def points(conn, customer_id):
    """The number of points a customer has."""
    customers.get(conn, customer_id)
    net = _net_bought(conn, customer_id) - _net_returned(conn, customer_id)
    return max(net, 0) // CENTS_PER_POINT
