"""Recompute daily_sales from the orders and returns.

It adds up with its own SQL, apart from the code that keeps the table up to
date, so that the two can be checked against each other.
"""
from ..db.connect import transaction

# Net and VAT of one order line, each rounded half up.
_LINE_NET = "(l.qty * l.unit_cents - (l.qty * l.unit_cents * l.discount_bp + 5000) / 10000)"
_LINE_VAT = "((%s * l.vat_bp + 5000) / 10000)" % _LINE_NET


def _eur(amount, ppm):
    """SQL for an amount (not negative) in EUR, half up.

    Whole units of the rate are taken apart first, so that a large amount does
    not overflow into a float.
    """
    return ("(((%(a)s) / %(r)s) * 1000000"
            " + (((%(a)s) %% %(r)s) * 2000000 + %(r)s) / (2 * %(r)s))"
            % {"a": amount, "r": ppm})


_SOLD = """SELECT o.confirm_date AS day, COUNT(DISTINCT o.id) AS orders,
                  SUM(%s) AS net, SUM(%s) AS vat
           FROM orders o JOIN order_lines l ON l.order_id = o.id
           WHERE o.status = 'confirmed'
           GROUP BY o.confirm_date""" % (_eur(_LINE_NET, "o.fx_ppm"), _eur(_LINE_VAT, "o.fx_ppm"))

# What had been returned of the same line before this return line.
_BEFORE = """(SELECT COALESCE(SUM(e.%s), 0) FROM return_lines e
              JOIN returns x ON x.id = e.return_id
              WHERE x.order_id = r.order_id AND e.line_no = l.line_no AND e.id < l.id)"""


def _returned_eur(column):
    """SQL for the EUR value of a credit note: all so far less all before."""
    before = _BEFORE % column
    return "%s - %s" % (_eur("%s + l.%s" % (before, column), "o.fx_ppm"),
                        _eur(before, "o.fx_ppm"))


_RETURNED = """SELECT r.date AS day, SUM(%s) AS net, SUM(%s) AS vat
               FROM returns r JOIN return_lines l ON l.return_id = r.id
               JOIN orders o ON o.id = r.order_id
               GROUP BY r.date""" % (_returned_eur("net_cents"), _returned_eur("vat_cents"))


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
