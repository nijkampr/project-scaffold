"""The EUR value of returned goods.

A credit note is worth the EUR value of everything returned of its line so far,
less that of what was returned before, so returning a line in parts takes off
what returning it at once would.
"""
from .. import fx

_SO_FAR = """SELECT l.net_cents, l.vat_cents, SUM(e.net_cents) AS net, SUM(e.vat_cents) AS vat
             FROM return_lines l
             JOIN returns r ON r.id = l.return_id
             JOIN returns er ON er.order_id = r.order_id
             JOIN return_lines e ON e.return_id = er.id AND e.line_no = l.line_no AND e.id <= l.id
             WHERE l.id = ?"""


def of(conn, return_line_id, ppm):
    """`net_cents`, `vat_cents` and `gross_cents` in EUR of one return line."""
    row = conn.execute(_SO_FAR, (return_line_id,)).fetchone()
    after = fx.shop_amounts({"net_cents": row["net"], "vat_cents": row["vat"]}, ppm)
    before = fx.shop_amounts({"net_cents": row["net"] - row["net_cents"],
                              "vat_cents": row["vat"] - row["vat_cents"]}, ppm)
    return {name: after[name] - before[name] for name in after}
