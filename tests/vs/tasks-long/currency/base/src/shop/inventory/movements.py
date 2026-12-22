"""Every change of stock is a movement with a reason and a reference.

`ref` is the id of the order for a sale or a cancellation, of the return for a
return and of the receipt for a receipt.
"""
from ..db.connect import insert
from ..errors import require
from ..orders import totals

REASONS = ("sale", "cancel", "return", "receipt", "count")


def book(conn, product_id, qty, reason, ref, date):
    """Add one movement. A negative quantity leaves the warehouse."""
    require(reason in REASONS, "unknown reason for a stock movement: %s" % reason)
    if qty == 0:
        return None
    return insert(conn, "stock_movements", {
        "product_id": product_id,
        "qty": qty,
        "reason": reason,
        "ref": ref,
        "date": date,
    })


def _book_lines(conn, order_id, date, reason, sign):
    for line in totals.order_lines(conn, order_id):
        if line["kind"] == "goods":
            book(conn, line["product_id"], sign * line["qty"], reason, order_id, date)


def book_order(conn, order_id, date):
    _book_lines(conn, order_id, date, "sale", -1)


def book_cancel(conn, order_id, date):
    _book_lines(conn, order_id, date, "cancel", 1)


def for_product(conn, product_id):
    return conn.execute(
        """SELECT id, product_id, qty, reason, ref, date FROM stock_movements
           WHERE product_id = ? ORDER BY id""", (product_id,)).fetchall()
