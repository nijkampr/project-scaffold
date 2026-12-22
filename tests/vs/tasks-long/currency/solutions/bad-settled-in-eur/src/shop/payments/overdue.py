"""The list of invoices that still have something open."""
from .. import dates, fx
from ..orders import create
from ..customers import customers
from ..documents import layout
from ..money import format_amount
from . import allocation


def rows(conn, date=None):
    """Open invoices, the one due first at the top.

    With a date, only those that fell due before that date are listed, each
    with the number of days it is late.
    """
    if date is not None:
        dates.check(date)
    result = []
    for balance in allocation.balances(conn):
        ppm = create.get(conn, balance["order_id"])["fx_ppm"]
        if balance["open_cents"] == 0 or balance["paid_cents"] >= fx.to_shop(balance["gross_cents"], ppm):
            continue
        days = None
        if date is not None:
            days = dates.days_between(balance["due_date"], date)
            if days <= 0:
                continue
        result.append({
            "order_id": balance["order_id"],
            "invoice": layout.invoice_number(balance["order_id"]),
            "customer_id": balance["customer_id"],
            "customer": customers.get(conn, balance["customer_id"])["name"],
            "due_date": balance["due_date"],
            "days_late": days,
            "open_cents": balance["open_cents"],
            "currency": balance["currency"],
        })
    result.sort(key=lambda row: (row["due_date"], row["order_id"]))
    return result


def render(items):
    """The text of `report overdue`."""
    if not items:
        return "Nothing open."
    text = []
    for row in items:
        line = "%s  order %d  %s  due %s  open %s" % (
            row["invoice"], row["order_id"], row["customer"], row["due_date"],
            format_amount(row["open_cents"], row["currency"]))
        if row["days_late"] is not None:
            line += "  %d days late" % row["days_late"]
        text.append(line)
    return "\n".join(text)
