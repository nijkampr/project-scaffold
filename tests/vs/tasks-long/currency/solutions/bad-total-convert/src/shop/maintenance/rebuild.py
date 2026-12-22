"""Recompute daily_sales from the orders and returns.

It adds up with its own SQL, apart from the code that keeps the table up to
date, so that the two can be checked against each other.
"""
from ..db.connect import transaction

# Net and VAT of one order line, each rounded half up.
_LINE_NET = "(l.qty * l.unit_cents - (l.qty * l.unit_cents * l.discount_bp + 5000) / 10000)"
_LINE_VAT = "((%s * l.vat_bp + 5000) / 10000)" % _LINE_NET

# A line amount in EUR: converted at the rate of its order, half up. Amounts are
# never negative here, so integer division does the rounding.
_SHOP = "((2 * %s * 1000000 + o.fx_ppm) / (2 * o.fx_ppm))"

_SOLD = """SELECT o.confirm_date AS day, COUNT(DISTINCT o.id) AS orders,
                  %s AS net, %s AS vat
           FROM orders o JOIN order_lines l ON l.order_id = o.id
           WHERE o.status = 'confirmed'
           GROUP BY o.confirm_date""" % (_SHOP % ("SUM(%s)" % _LINE_NET), _SHOP % ("SUM(%s)" % _LINE_VAT))

_RETURNED = """SELECT r.date AS day, SUM(%s) AS net, SUM(%s) AS vat
               FROM returns r JOIN return_lines l ON l.return_id = r.id
               JOIN orders o ON o.id = r.order_id
               GROUP BY r.date""" % (_SHOP % "l.net_cents", _SHOP % "l.vat_cents")


def compute(conn):
    """What daily_sales should hold: day -> (orders, net, vat, gross)."""
    days = {}
    for row in conn.execute(_SOLD):
        days[row["day"]] = [row["orders"], row["net"], row["vat"]]
    for row in conn.execute(_RETURNED):
        entry = days.setdefault(row["day"], [0, 0, 0])
        entry[1] -= row["net"]
        entry[2] -= row["vat"]
    return {
        day: (orders, net, vat, net + vat)
        for day, (orders, net, vat) in sorted(days.items())
        if orders or net or vat
    }


def rebuild(conn):
    """Replace the stored summary and return the number of days in it."""
    days = compute(conn)
    with transaction(conn):
        conn.execute("DELETE FROM daily_sales")
        for day, values in days.items():
            conn.execute(
                """INSERT INTO daily_sales (day, orders, net_cents, vat_cents, gross_cents)
                   VALUES (?, ?, ?, ?, ?)""", (day,) + values)
    return len(days)
