"""Money received for confirmed orders."""
from .. import audit, dates
from ..db.connect import insert, transaction
from ..errors import require
from ..money import format_amount
from ..orders import create
from . import allocation


def pay(conn, order_id, amount_cents, date, reference=None):
    """Book a payment in the currency of the order.

    More than what is open is refused.
    """
    code = create.confirmed(conn, order_id)["currency"]
    dates.check(date)
    require(amount_cents > 0, "a payment must be above zero")
    reference = (reference or "").strip() or None
    require(reference is None or len(reference) <= 60,
            "a payment reference is at most 60 characters")
    open_cents = allocation.balance(conn, order_id)["open_cents"]
    require(amount_cents <= open_cents,
            "payment of %s is more than the open %s"
            % (format_amount(amount_cents, code), format_amount(open_cents, code)))
    with transaction(conn):
        payment_id = insert(conn, "payments", {
            "order_id": order_id,
            "date": date,
            "amount_cents": amount_cents,
            "reference": reference,
        })
        audit.write(conn, order_id, "payment", payment_id=payment_id, date=date,
                    amount_cents=amount_cents, currency=code, reference=reference)
    return payment_id


def for_order(conn, order_id):
    return conn.execute(
        """SELECT id, order_id, date, amount_cents, reference FROM payments
           WHERE order_id = ? ORDER BY id""",
        (order_id,)).fetchall()
