"""Goods that come back.

Each return is one line of one order and gets its own credit note. The credit
is worked out so that returning a line in parts comes to exactly the same
amount as returning it at once.
"""
from .. import audit, dates
from ..db.connect import insert, transaction
from ..errors import NotFound, require
from ..inventory import movements
from ..money import SHOP_CURRENCY, percent_of
from ..orders import create, totals
from ..reports import summaries
from . import reasons


def returned_qty(conn, order_id, line_no):
    row = conn.execute(
        """SELECT SUM(l.qty) FROM return_lines l JOIN returns r ON r.id = l.return_id
           WHERE r.order_id = ? AND l.line_no = ?""", (order_id, line_no)).fetchone()
    return row[0] or 0


def _goods_line(conn, order_id, line_no):
    for line in totals.order_lines(conn, order_id):
        if line["line_no"] == line_no:
            require(line["kind"] == "goods", "line %d is not goods" % line_no)
            return line
    raise NotFound("no line %s on order %s" % (line_no, order_id))


def credit_for(line, before, qty):
    """Net and VAT to credit for `qty` units when `before` already came back."""
    def amounts(units):
        net = totals.net_of(units, line["unit_cents"], line["discount_bp"])
        return net, percent_of(net, line["vat_bp"])

    net_after, vat_after = amounts(before + qty)
    net_before, vat_before = amounts(before)
    return net_after - net_before, vat_after - vat_before


def _check_window(cfg, order, date):
    if cfg is None or cfg.return_window_days == 0:
        return
    require(dates.days_between(order["confirm_date"], date) <= cfg.return_window_days,
            "goods can come back within %d days of the sale" % cfg.return_window_days)


def return_goods(conn, order_id, line_no, qty, date, reason=None, restock=True, cfg=None):
    """Take goods back and return the number of the credit note.

    Goods that are not fit for sale are credited but not put back into stock.
    With `cfg` the return window of the configuration is checked.
    """
    order = create.confirmed(conn, order_id)
    dates.check(date)
    require(date >= order["confirm_date"], "a return cannot be dated before the sale")
    require(qty > 0, "quantity must be above zero")
    reasons.check(reason)
    _check_window(cfg, order, date)
    line = _goods_line(conn, order_id, line_no)
    before = returned_qty(conn, order_id, line_no)
    require(before + qty <= line["qty"],
            "only %d of line %d can still be returned" % (line["qty"] - before, line_no))
    net, vat = credit_for(line, before, qty)
    with transaction(conn):
        return_id = insert(conn, "returns", {
            "order_id": order_id,
            "date": date,
            "reason": reason,
            "restock": 1 if restock else 0,
        })
        insert(conn, "return_lines", {
            "return_id": return_id,
            "line_no": line_no,
            "qty": qty,
            "net_cents": net,
            "vat_cents": vat,
        })
        audit.write(conn, order_id, "return", return_id=return_id, date=date, line=line_no,
                    qty=qty, net_cents=net, vat_cents=vat, currency=SHOP_CURRENCY,
                    reason=reason, restock="yes" if restock else "no")
        if restock:
            movements.book(conn, line["product_id"], qty, "return", return_id, date)
        summaries.on_return(conn, return_id)
    return return_id
