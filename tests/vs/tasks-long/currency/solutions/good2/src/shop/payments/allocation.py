"""Setting payments and credit notes off against orders.

What is open on an order is its total less what was paid and credited. When
that comes out below zero, nothing is open and the difference is owed back to
the customer.

The `_cents` of a balance are in the currency of the order. The `shop_` values
are in EUR, for figures that add up more than one order.
"""
from .. import fx
from ..orders import create, totals
from ..returns import values


def paid(conn, order_id):
    row = conn.execute(
        "SELECT SUM(amount_cents) FROM payments WHERE order_id = ?", (order_id,)).fetchone()
    return row[0] or 0


def credited(conn, order_id):
    row = conn.execute(
        """SELECT SUM(l.net_cents + l.vat_cents)
           FROM return_lines l JOIN returns r ON r.id = l.return_id
           WHERE r.order_id = ?""", (order_id,)).fetchone()
    return row[0] or 0


def _balance(conn, order):
    gross = totals.order_total(conn, order["id"])
    received = paid(conn, order["id"])
    returned = credited(conn, order["id"])
    rest = gross - received - returned
    ppm = order["fx_ppm"]
    shop_gross = totals.shop_order_totals(conn, order["id"])["gross_cents"]
    shop_received = sum(
        fx.to_shop(row["amount_cents"], ppm) for row in conn.execute(
            "SELECT amount_cents FROM payments WHERE order_id = ? ORDER BY id", (order["id"],)))
    shop_returned = sum(line["shop_net_cents"] + line["shop_vat_cents"]
                        for line in values.lines(conn, order["id"]))
    shop_rest = shop_gross - shop_received - shop_returned
    return {
        "order_id": order["id"],
        "customer_id": order["customer_id"],
        "confirm_date": order["confirm_date"],
        "due_date": order["due_date"],
        "gross_cents": gross,
        "paid_cents": received,
        "credited_cents": returned,
        "open_cents": max(rest, 0),
        "refund_cents": max(-rest, 0),
        "currency": order["currency"],
        "shop_gross_cents": shop_gross,
        "shop_paid_cents": shop_received,
        "shop_credited_cents": shop_returned,
        # Nothing open in the order's currency is nothing open in EUR, so the
        # cents that rounding leaves behind are never asked for.
        "shop_open_cents": max(shop_rest, 0) if rest > 0 else 0,
        "shop_refund_cents": max(-shop_rest, 0) if rest < 0 else 0,
    }


def balance(conn, order_id):
    """The balance of one confirmed order."""
    return _balance(conn, create.confirmed(conn, order_id))


def balances(conn, customer_id=None):
    """The balances of all confirmed orders, or of one customer's."""
    sql = """SELECT id, customer_id, confirm_date, due_date, currency, fx_ppm FROM orders
             WHERE status = 'confirmed'"""
    args = []
    if customer_id is not None:
        sql += " AND customer_id = ?"
        args.append(customer_id)
    rows = conn.execute(sql + " ORDER BY id", args).fetchall()
    return [_balance(conn, row) for row in rows]


def open_amount(conn, order_id):
    """What is still to be paid on an order, in cents."""
    return balance(conn, order_id)["open_cents"]
