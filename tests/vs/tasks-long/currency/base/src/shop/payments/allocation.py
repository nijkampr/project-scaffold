"""Setting payments and credit notes off against orders.

What is open on an order is its total less what was paid and credited. When
that comes out below zero, nothing is open and the difference is owed back to
the customer.
"""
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
        "gross_cents": gross,
        "paid_cents": received,
        "credited_cents": returned,
        "open_cents": max(rest, 0),
        "refund_cents": max(-rest, 0),
    }


def balance(conn, order_id):
    """The balance of one confirmed order."""
    return _balance(conn, create.confirmed(conn, order_id))


def balances(conn, customer_id=None):
    """The balances of all confirmed orders, or of one customer's."""
    sql = "SELECT id, customer_id, confirm_date, due_date FROM orders WHERE status = 'confirmed'"
    args = []
    if customer_id is not None:
        sql += " AND customer_id = ?"
        args.append(customer_id)
    rows = conn.execute(sql + " ORDER BY id", args).fetchall()
    return [_balance(conn, row) for row in rows]


def open_amount(conn, order_id):
    """What is still to be paid on an order, in cents."""
    return balance(conn, order_id)["open_cents"]
