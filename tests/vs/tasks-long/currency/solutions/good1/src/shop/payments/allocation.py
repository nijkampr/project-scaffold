"""Setting payments and credit notes off against orders.

What is open on an order is its total less what was paid and credited. When
that comes out below zero, nothing is open and the difference is owed back to
the customer.
"""
from .. import fx
from ..money import SHOP_CURRENCY
from ..orders import create, totals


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
    return {
        "order_id": order["id"],
        "customer_id": order["customer_id"],
        "confirm_date": order["confirm_date"],
        "due_date": order["due_date"],
        "currency": order["currency"],
        "fx_ppm": order["fx_ppm"],
        "gross_cents": gross,
        "paid_cents": received,
        "credited_cents": returned,
        "open_cents": max(rest, 0),
        "refund_cents": max(-rest, 0),
    }


def in_shop(conn, item):
    """The amounts of a balance in EUR, for figures that add up several orders.

    The total is converted line by line, payments and credit notes one by one,
    and what is open or owed back is worked out from those.
    """
    order_id, ppm = item["order_id"], item["fx_ppm"]
    result = dict(item)
    result["gross_cents"] = totals.add_up_shop(totals.order_lines(conn, order_id))["gross_cents"]
    result["paid_cents"] = sum(fx.to_shop(row["amount_cents"], ppm) for row in conn.execute(
        "SELECT amount_cents FROM payments WHERE order_id = ? ORDER BY id", (order_id,)))
    result["credited_cents"] = sum(
        fx.to_shop(row["net_cents"], ppm) + fx.to_shop(row["vat_cents"], ppm)
        for row in conn.execute(
            """SELECT l.net_cents, l.vat_cents FROM return_lines l
               JOIN returns r ON r.id = l.return_id
               WHERE r.order_id = ? ORDER BY l.id""", (order_id,)))
    rest = result["gross_cents"] - result["paid_cents"] - result["credited_cents"]
    # Nothing open or owed in the order's currency is nothing in EUR either, so
    # the cents that rounding leaves behind are never asked for.
    result["open_cents"] = max(rest, 0) if item["open_cents"] else 0
    result["refund_cents"] = max(-rest, 0) if item["refund_cents"] else 0
    result["currency"], result["fx_ppm"] = SHOP_CURRENCY, fx.PPM
    return result


def balance(conn, order_id):
    """The balance of one confirmed order."""
    return _balance(conn, create.confirmed(conn, order_id))


def balances(conn, customer_id=None):
    """The balances of all confirmed orders, or of one customer's."""
    sql = ("SELECT id, customer_id, confirm_date, due_date, currency, fx_ppm FROM orders "
           "WHERE status = 'confirmed'")
    args = []
    if customer_id is not None:
        sql += " AND customer_id = ?"
        args.append(customer_id)
    rows = conn.execute(sql + " ORDER BY id", args).fetchall()
    return [_balance(conn, row) for row in rows]


def open_amount(conn, order_id):
    """What is still to be paid on an order, in cents."""
    return balance(conn, order_id)["open_cents"]
