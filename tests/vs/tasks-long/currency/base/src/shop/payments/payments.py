"""Money received for confirmed orders."""
from .. import audit, dates
from ..db.connect import insert, transaction
from ..errors import require
from ..money import SHOP_CURRENCY, format_amount
from ..orders import create
from . import allocation


def pay(conn, order_id, amount_cents, date):
    """Book a payment. More than what is open is refused."""
    create.confirmed(conn, order_id)
    dates.check(date)
    require(amount_cents > 0, "a payment must be above zero")
    open_cents = allocation.balance(conn, order_id)["open_cents"]
    require(amount_cents <= open_cents,
            "payment of %s is more than the open %s"
            % (format_amount(amount_cents), format_amount(open_cents)))
    with transaction(conn):
        payment_id = insert(conn, "payments", {
            "order_id": order_id,
            "date": date,
            "amount_cents": amount_cents,
        })
        audit.write(conn, order_id, "payment", payment_id=payment_id, date=date,
                    amount_cents=amount_cents, currency=SHOP_CURRENCY)
    return payment_id


def for_order(conn, order_id):
    return conn.execute(
        "SELECT id, order_id, date, amount_cents FROM payments WHERE order_id = ? ORDER BY id",
        (order_id,)).fetchall()
