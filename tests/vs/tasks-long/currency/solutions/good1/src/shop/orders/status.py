"""Confirming and cancelling orders.

An order goes from draft to confirmed, and from draft or confirmed to
cancelled. Nothing comes back from cancelled.
"""
from .. import audit, dates
from ..customers import customers, limits
from ..db.connect import transaction
from ..errors import require
from ..inventory import movements
from ..reports import summaries
from ..shipping import fees
from . import create, totals


def confirm(conn, cfg, order_id, date):
    """Confirm a draft: add shipping, check the credit limit and book it."""
    order = create.get_draft(conn, order_id)
    dates.check(date)
    require(date >= order["date"], "an order cannot be confirmed before its own date")
    customers.require_not_blocked(conn, order["customer_id"])
    lines = totals.order_lines(conn, order_id)
    require(any(line["kind"] == "goods" for line in lines), "order %d has no lines" % order_id)
    due = dates.add_days(date, cfg.payment_days)
    with transaction(conn):
        fees.add_fee_line(conn, cfg, order_id)
        new_cents = totals.add_up_shop(totals.order_lines(conn, order_id))["gross_cents"]
        limits.check(conn, order["customer_id"], new_cents)
        conn.execute(
            "UPDATE orders SET status = 'confirmed', confirm_date = ?, due_date = ? WHERE id = ?",
            (date, due, order_id))
        audit.write(conn, order_id, "confirm", status="confirmed", confirm_date=date, due_date=due)
        movements.book_order(conn, order_id, date)
        summaries.on_confirm(conn, order_id)


def cancel(conn, order_id):
    """Cancel an order that has no payments and no returns."""
    order = create.get(conn, order_id)
    require(order["status"] != "cancelled", "order %d is already cancelled" % order_id)
    paid = conn.execute(
        "SELECT COUNT(*) FROM payments WHERE order_id = ?", (order_id,)).fetchone()[0]
    require(paid == 0, "order %d has payments and cannot be cancelled" % order_id)
    returned = conn.execute(
        "SELECT COUNT(*) FROM returns WHERE order_id = ?", (order_id,)).fetchone()[0]
    require(returned == 0, "order %d has returns and cannot be cancelled" % order_id)
    with transaction(conn):
        if order["status"] == "confirmed":
            summaries.on_cancel(conn, order_id)
            movements.book_cancel(conn, order_id, order["confirm_date"])
        conn.execute("UPDATE orders SET status = 'cancelled' WHERE id = ?", (order_id,))
        audit.write(conn, order_id, "cancel", status="cancelled")
